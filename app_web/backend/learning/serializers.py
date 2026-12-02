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
    AIConnection,
    AIProvider,
    Learner,
    Level,
    User,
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
        provider = (
            AIProvider.objects.filter(slug='google-gemini', is_active=True).first()
            or AIProvider.objects.filter(is_active=True).first()
        )
        if provider is not None:
            AIConnection.objects.create(
                provider=provider,
                learner=learner,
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

    audio = serializers.FileField(
        allow_empty_file=False
    )

    history = serializers.JSONField(
        required=False,
        default=list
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

    def validate_history(self, history):
        if not isinstance(history, list):
            raise serializers.ValidationError(
                "History must be a list"
            )

        for message in history:
            if (
                not isinstance(message, dict)
                or message.get("role") not in (
                    "user", "assistant"
                )
                or not isinstance(
                    message.get("content"), str
                )
            ):
                raise serializers.ValidationError(
                    "Invalid history message"
                )

        return history
