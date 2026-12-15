import re

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken, TokenError

from .models import (
    Administrator,
    Advancement,
    AIConnection,
    AIProvider,
    DiagnosticExam,
    DiagnosticExamResult,
    Exam,
    FreeSession,
    GrammarTopic,
    InterestCategory,
    InterestCategoryVocabulary,
    Learner,
    Lesson,
    Level,
    Option,
    PracticeSession,
    Question,
    RoleplayScenario,
    Topic,
    Unit,
    UnitExam,
    UnitExamResult,
    User,
    VocabularyTopic,
    validate_unal_email,
)


class LevelSummarySerializer(serializers.ModelSerializer):
    language_code = serializers.CharField(source='language.code', read_only=True)

    class Meta:
        model = Level
        fields = ['id', 'code', 'name', 'description', 'display_order', 'language_code']


class LearnerProfileSerializer(serializers.ModelSerializer):
    level = LevelSummarySerializer(read_only=True)
    has_diagnostic_exam = serializers.SerializerMethodField()
    available_tokens = serializers.SerializerMethodField()
    selected_provider = serializers.SerializerMethodField()

    class Meta:
        model = Learner
        fields = [
            'program',
            'level',
            'has_diagnostic_exam',
            'available_tokens',
            'selected_provider',
        ]

    def get_has_diagnostic_exam(self, obj: Learner) -> bool:
        return obj.diagnostic_exam_id is not None

    def _get_active_connection(self, obj: Learner):
        connections = list(obj.ai_connections.select_related('provider').all())
        if not connections:
            return None
        for conn in connections:
            if conn.is_selected:
                return conn
        return connections[0]

    def get_available_tokens(self, obj: Learner) -> int:
        conn = self._get_active_connection(obj)
        return conn.available_tokens if conn else 0

    def get_selected_provider(self, obj: Learner):
        conn = self._get_active_connection(obj)
        if not conn:
            return None
        return {
            'id': conn.provider_id,
            'name': conn.provider.name,
            'slug': conn.provider.slug,
            'has_custom_api_key': conn.has_custom_api_key,
        }


class AdministratorProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Administrator
        fields = [
            'department',
            'association',
            'can_manage_curriculum',
            'can_moderate_users',
        ]


class UserProfileSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    needs_onboarding = serializers.SerializerMethodField()
    learner = serializers.SerializerMethodField()
    administrator = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'username',
            'name',
            'is_active',
            'is_restricted',
            'role',
            'needs_onboarding',
            'learner',
            'administrator',
        ]

    def get_role(self, obj: User) -> str:
        if obj.is_administrator:
            return 'administrator'
        if obj.is_learner:
            return 'learner'
        return 'user'

    def get_needs_onboarding(self, obj: User) -> bool:
        if not obj.is_learner:
            return False
        return obj.learner.level_id is None

    def get_learner(self, obj: User):
        if not obj.is_learner:
            return None
        return LearnerProfileSerializer(obj.learner).data

    def get_administrator(self, obj: User):
        if not obj.is_administrator:
            return None
        return AdministratorProfileSerializer(obj.administrator).data


class UpdateProfileSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100, required=False)
    program = serializers.CharField(max_length=100, required=False)

    def validate_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError('El nombre no puede estar vacío.')
        return cleaned

    def validate_program(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError('El programa académico no puede estar vacío.')
        return cleaned


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    email = serializers.EmailField(max_length=150)
    program = serializers.CharField(max_length=100)
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    password_confirm = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        style={'input_type': 'password'},
    )

    def validate_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError('El nombre es obligatorio.')
        return cleaned

    def validate_program(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError('El programa académico es obligatorio.')
        return cleaned

    def validate_email(self, value: str) -> str:
        normalized = value.strip().lower()
        try:
            validate_unal_email(normalized)
        except Exception as exc:
            raise serializers.ValidationError(exc.messages[0] if hasattr(exc, 'messages') else str(exc))
        if User.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError('Ya existe una cuenta registrada con este correo institucional.')
        return normalized

    def validate(self, attrs):
        password = attrs.get('password')
        password_confirm = attrs.get('password_confirm')
        if password_confirm not in (None, '') and password != password_confirm:
            raise serializers.ValidationError({'password_confirm': 'Las contraseñas no coinciden.'})
        validate_password(password)
        return attrs

    def _generate_unique_username(self, email: str) -> str:
        local_part = email.split('@', 1)[0]
        base = re.sub(r'[^a-zA-Z0-9._-]', '_', local_part)[:130] or 'learner'
        candidate = base
        counter = 1
        while User.objects.filter(username=candidate).exists():
            candidate = f'{base}_{counter}'
            counter += 1
        return candidate

    @transaction.atomic
    def create(self, validated_data):
        email = validated_data['email']
        user = User.objects.create_user(
            username=self._generate_unique_username(email),
            email=email,
            name=validated_data['name'],
            password=validated_data['password'],
        )
        learner = Learner.objects.create(
            user=user,
            program=validated_data['program'],
            level=None,
        )
        from .services.ai_selection import get_default_model

        default_model = get_default_model()
        provider = default_model.provider if default_model else (
            AIProvider.objects.filter(is_active=True).first()
        )
        if provider is not None:
            AIConnection.objects.create(
                provider=provider,
                learner=learner,
                selected_model=default_model,
                available_tokens=getattr(settings, 'DEFAULT_INITIAL_TOKENS', 50000),
                is_selected=True,
            )
        return user


class HaleunTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        email_field = self.username_field
        if email_field in attrs and isinstance(attrs[email_field], str):
            attrs[email_field] = attrs[email_field].strip().lower()

        data = super().validate(attrs)
        if self.user.is_restricted:
            raise AuthenticationFailed('Tu cuenta se encuentra restringida temporalmente.')

        data['user'] = UserProfileSerializer(self.user).data
        return data


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def validate_refresh(self, value: str) -> str:
        try:
            self._token = RefreshToken(value)
        except TokenError as exc:
            raise serializers.ValidationError('Token de refresco inválido o expirado.') from exc
        return value

    def save(self, **kwargs):
        self._token.blacklist()


class StartLowestLevelSerializer(serializers.Serializer):
    language_code = serializers.CharField(max_length=10, required=False, default='en')

    def validate_language_code(self, value: str) -> str:
        return value.strip().lower() or 'en'

class ConversationTurnSerializer(serializers.Serializer):

    session_id = serializers.IntegerField(min_value=1)

    audio = serializers.FileField(
        allow_empty_file=False
    )

    language = serializers.ChoiceField(
        choices=["en", "es"],
        default="en"
    )

    def validate_audio(self, audio):
        max_size = 10 * 1024 * 1024

        if audio.size > max_size:
            raise serializers.ValidationError(
                "Audio exceeds 10 MiB limit"
            )

        return audio


class UnitSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Unit
        fields = ['id', 'title', 'order_index', 'objective']


class VocabularyTopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = VocabularyTopic
        fields = ['id', 'name', 'word', 'definition', 'example_sentence']


class GrammarTopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = GrammarTopic
        fields = ['id', 'name', 'rule_name', 'structure_formula']


class TopicSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Topic
        fields = ['id', 'name']


class RoleplayScenarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoleplayScenario
        fields = ['id', 'scenario_title', 'character_role', 'roleplay_context']


class LessonSummarySerializer(serializers.ModelSerializer):
    lesson_type = serializers.CharField(read_only=True)
    unit = UnitSummarySerializer(read_only=True)
    level = LevelSummarySerializer(source='unit.level', read_only=True)
    status = serializers.SerializerMethodField()

    class Meta:
        model = Lesson
        fields = [
            'id',
            'title',
            'lesson_type',
            'order_index',
            'learning_objective',
            'unit',
            'level',
            'status',
        ]

    def get_status(self, obj: Lesson) -> str:
        return self.context.get('lesson_statuses', {}).get(obj.pk, 'locked')


class LessonDetailSerializer(LessonSummarySerializer):
    content = serializers.SerializerMethodField()

    class Meta(LessonSummarySerializer.Meta):
        fields = LessonSummarySerializer.Meta.fields + ['content']

    def get_content(self, obj: Lesson):
        lesson_type = obj.lesson_type

        if lesson_type == 'vocabulary':
            return {
                'topics': VocabularyTopicSerializer(
                    obj.vocabularylesson.topics.all(),
                    many=True,
                ).data,
            }

        if lesson_type == 'grammar':
            return {
                'topics': GrammarTopicSerializer(
                    obj.grammarlesson.topics.all(),
                    many=True,
                ).data,
            }

        if lesson_type == 'roleplay':
            roleplay = obj.roleplaylesson
            return {
                'scenario': RoleplayScenarioSerializer(
                    roleplay.roleplay_scenario
                ).data,
                'topics': TopicSummarySerializer(
                    roleplay.topics.all(),
                    many=True,
                ).data,
            }

        return {}


class OptionLearnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Option
        fields = ['id', 'text']


class QuestionLearnerSerializer(serializers.ModelSerializer):
    options = OptionLearnerSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ['id', 'order_index', 'question_text', 'options']


class UnitExamResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = UnitExamResult
        fields = [
            'id',
            'unit_exam',
            'score',
            'approved',
            'feedback',
            'created_at',
        ]


class DiagnosticExamResultSerializer(serializers.ModelSerializer):
    level_assessed = LevelSummarySerializer(read_only=True)

    class Meta:
        model = DiagnosticExamResult
        fields = [
            'id',
            'diagnostic_exam',
            'score',
            'level_assessed',
            'feedback',
            'skill_breakdown',
            'created_at',
        ]


class ExamSummarySerializer(serializers.ModelSerializer):
    exam_type = serializers.SerializerMethodField()
    unit = serializers.SerializerMethodField()
    language = serializers.SerializerMethodField()
    question_count = serializers.SerializerMethodField()
    latest_result = serializers.SerializerMethodField()

    class Meta:
        model = Exam
        fields = [
            'id',
            'exam_type',
            'max_score',
            'passing_score',
            'question_count',
            'unit',
            'language',
            'latest_result',
        ]

    def _unit_exam(self, obj: Exam):
        if isinstance(obj, UnitExam):
            return obj
        return getattr(obj, 'unitexam', None)

    def _diagnostic_exam(self, obj: Exam):
        if isinstance(obj, DiagnosticExam):
            return obj
        return getattr(obj, 'diagnosticexam', None)

    def get_exam_type(self, obj: Exam) -> str:
        if self._unit_exam(obj) is not None:
            return 'unit'
        if self._diagnostic_exam(obj) is not None:
            return 'diagnostic'
        return 'base'

    def get_unit(self, obj: Exam):
        unit_exam = self._unit_exam(obj)
        if unit_exam is None:
            return None
        return UnitSummarySerializer(unit_exam.unit).data

    def get_language(self, obj: Exam):
        diagnostic_exam = self._diagnostic_exam(obj)
        if diagnostic_exam is None:
            return None
        return {
            'id': diagnostic_exam.language_id,
            'name': diagnostic_exam.language.name,
            'code': diagnostic_exam.language.code,
        }

    def get_question_count(self, obj: Exam) -> int:
        return obj.questions.count()

    def get_latest_result(self, obj: Exam):
        learner = self.context.get('learner')
        if learner is None:
            return None

        unit_exam = self._unit_exam(obj)
        if unit_exam is not None:
            result = (
                unit_exam.results.filter(learner=learner)
                .order_by('-created_at')
                .first()
            )
            return UnitExamResultSerializer(result).data if result else None

        diagnostic_exam = self._diagnostic_exam(obj)
        if diagnostic_exam is not None:
            result = (
                diagnostic_exam.results.filter(learner=learner)
                .order_by('-created_at')
                .first()
            )
            return DiagnosticExamResultSerializer(result).data if result else None

        return None


class ExamDetailSerializer(ExamSummarySerializer):
    questions = QuestionLearnerSerializer(many=True, read_only=True)

    class Meta(ExamSummarySerializer.Meta):
        fields = ExamSummarySerializer.Meta.fields + ['questions']


class ExamAnswerSerializer(serializers.Serializer):
    question_id = serializers.IntegerField()
    option_id = serializers.IntegerField()


class ExamSubmissionSerializer(serializers.Serializer):
    answers = ExamAnswerSerializer(many=True, allow_empty=False)

    def validate_answers(self, value):
        exam = self.context.get('exam')
        if exam is None:
            return value

        questions = {
            question.pk: question
            for question in exam.questions.prefetch_related('options')
        }
        seen_questions = set()

        for answer in value:
            question_id = answer['question_id']
            option_id = answer['option_id']

            if question_id in seen_questions:
                raise serializers.ValidationError(
                    'Cada pregunta debe responderse una sola vez.'
                )
            seen_questions.add(question_id)

            question = questions.get(question_id)
            if question is None:
                raise serializers.ValidationError(
                    f'La pregunta {question_id} no pertenece a este examen.'
                )

            if not any(option.pk == option_id for option in question.options.all()):
                raise serializers.ValidationError(
                    f'La opción {option_id} no pertenece a la pregunta {question_id}.'
                )

        return value


class LessonCompleteSerializer(serializers.Serializer):
    evaluation_score = serializers.FloatField(min_value=0, max_value=100)
    feedback = serializers.CharField(required=False, allow_blank=True, default='')


class AdvancementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Advancement
        fields = [
            'id',
            'lesson',
            'evaluation_score',
            'feedback',
            'completed_at',
        ]


class ConversationStartSerializer(serializers.Serializer):
    MODE_LESSON = 'lesson'
    MODE_FREE = 'free'
    MODE_CHOICES = (
        (MODE_LESSON, 'Lesson'),
        (MODE_FREE, 'Free conversation'),
    )

    mode = serializers.ChoiceField(choices=MODE_CHOICES)
    lesson_id = serializers.IntegerField(required=False, min_value=1)
    interest_category_id = serializers.IntegerField(required=False, min_value=1)

    def validate(self, attrs):
        mode = attrs['mode']

        if mode == self.MODE_LESSON:
            if attrs.get('lesson_id') is None:
                raise serializers.ValidationError(
                    {'lesson_id': 'La lección es obligatoria.'}
                )
        elif attrs.get('interest_category_id') is None:
            raise serializers.ValidationError(
                {'interest_category_id': 'La categoría es obligatoria.'}
            )

        return attrs


class InterestCategorySerializer(serializers.ModelSerializer):
    language_code = serializers.CharField(source='language.code', read_only=True)
    target_vocabulary = serializers.SerializerMethodField()

    class Meta:
        model = InterestCategory
        fields = ['id', 'name', 'description', 'language_code', 'target_vocabulary']

    def get_target_vocabulary(self, obj: InterestCategory):
        learner = self.context.get('learner')
        level = learner.level if learner is not None else None
        if level is None:
            return []

        mappings = (
            InterestCategoryVocabulary.objects.filter(
                interest_category=obj,
                level=level,
            )
            .select_related('vocabulary_topic')
            .order_by('vocabulary_topic__word')
        )

        return [
            {
                'id': mapping.vocabulary_topic_id,
                'word': mapping.vocabulary_topic.word,
                'definition': mapping.vocabulary_topic.definition,
                'example_sentence': mapping.vocabulary_topic.example_sentence,
            }
            for mapping in mappings
        ]


class ConversationSessionSummarySerializer(serializers.Serializer):
    session_id = serializers.IntegerField(source='pk')
    mode = serializers.SerializerMethodField()
    context = serializers.SerializerMethodField()
    finished = serializers.BooleanField()
    completed_at = serializers.DateTimeField(allow_null=True)
    evaluation_score = serializers.FloatField(allow_null=True)
    feedback = serializers.CharField()
    lesson_completed = serializers.SerializerMethodField()
    advancement_id = serializers.SerializerMethodField()

    def _resolved(self, obj):
        from .services.conversation_sessions import resolve_session

        return resolve_session(obj)

    def get_mode(self, obj) -> str:
        resolved = self._resolved(obj)
        if isinstance(resolved, PracticeSession):
            return 'lesson'
        if isinstance(resolved, FreeSession):
            return 'free'
        return 'unknown'

    def get_context(self, obj):
        resolved = self._resolved(obj)

        if isinstance(resolved, PracticeSession):
            lesson = resolved.lesson
            level = lesson.unit.level
            return {
                'lesson_id': lesson.pk,
                'title': lesson.title,
                'lesson_type': lesson.lesson_type,
                'learning_objective': lesson.learning_objective,
                'unit': {
                    'id': lesson.unit_id,
                    'title': lesson.unit.title,
                    'order_index': lesson.unit.order_index,
                },
                'level': {
                    'id': level.pk,
                    'code': level.code,
                    'name': level.name,
                },
            }

        if isinstance(resolved, FreeSession):
            category = resolved.interest_category
            level = resolved.learner.level
            return {
                'interest_category': {
                    'id': category.pk,
                    'name': category.name,
                    'description': category.description,
                },
                'level': (
                    {
                        'id': level.pk,
                        'code': level.code,
                        'name': level.name,
                    }
                    if level is not None
                    else None
                ),
                'target_vocabulary': InterestCategorySerializer(
                    category,
                    context={'learner': resolved.learner},
                ).data['target_vocabulary'],
            }

        return {}

    def get_lesson_completed(self, obj) -> bool:
        resolved = self._resolved(obj)
        return (
            isinstance(resolved, PracticeSession)
            and self.context.get('advancement') is not None
        )

    def get_advancement_id(self, obj):
        advancement = self.context.get('advancement')
        return advancement.pk if advancement is not None else None
