from datetime import timedelta

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .security import decrypt_secret, encrypt_secret

UNAL_EMAIL_DOMAIN = "unal.edu.co"


def validate_unal_email(value: str) -> None:
    """Restrict user registration and accounts to @unal.edu.co addresses (FR02, NFR06).

    The address must have exactly one ``@``, a non-empty local part without
    whitespace, and the domain must be exactly ``unal.edu.co``. A plain
    ``endswith`` check is not enough: ``x@evil.com@unal.edu.co`` ends with the
    institutional suffix but is not an institutional address.
    """
    normalized = (value or "").strip().lower()
    local_part, at_sign, domain = normalized.partition("@")
    if (
        not at_sign
        or not local_part
        or domain != UNAL_EMAIL_DOMAIN
        or any(char.isspace() for char in local_part)
    ):
        raise ValidationError(
            "El correo debe pertenecer al dominio institucional @unal.edu.co.",
            code="invalid_institutional_email",
        )

    def __str__(self):
        return str(self.name)


# ==========================================
# 1. USUARIOS Y PERFILES
# ==========================================


class User(AbstractUser):
    """Base institutional user authenticated by @unal.edu.co email."""

    name = models.CharField(max_length=100)
    email = models.EmailField(
        max_length=150, unique=True, validators=[validate_unal_email]
    )
    is_restricted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "name"]

    @property
    def is_learner(self) -> bool:
        return hasattr(self, "learner")

    @property
    def is_administrator(self) -> bool:
        return hasattr(self, "administrator")

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        # Field validators only run on full_clean()/forms/serializers, so
        # create_user(), the ORM and scripts would bypass them. Enforce the
        # institutional-domain rule (FR02, NFR06) on every write of the email.
        # Partial saves that do not touch the email (e.g. Django's
        # save(update_fields=['last_login']) on login) are skipped so legacy
        # accounts are not locked out.
        update_fields = kwargs.get("update_fields")
        if update_fields is None or "email" in update_fields:
            validate_unal_email(self.email)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.name} ({self.email})"


class Administrator(models.Model):
    """Administrator profile with content management and moderation capabilities."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="administrator",
    )
    department = models.CharField(max_length=100)
    association = models.CharField(max_length=100)
    can_manage_curriculum = models.BooleanField(default=True)
    can_moderate_users = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"Admin: {self.user.name}"


class Learner(models.Model):
    """Student profile tracking CEFR level and initial diagnostic exam result."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="learner",
    )
    program = models.CharField(max_length=100)
    level = models.ForeignKey(
        "Level",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="learners",
    )
    diagnostic_exam = models.OneToOneField(
        "DiagnosticExamResult",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_learner",
    )

    def __str__(self) -> str:
        level_code = self.level.code if self.level else "Sin nivel"
        return f"Learner: {self.user.name} ({level_code})"


# ==========================================
# 2. MALLA CURRICULAR
# ==========================================


class Language(models.Model):
    """Supported foreign language (extensible via DB configuration, NFR22)."""

    name = models.CharField(max_length=50, unique=True)
    code = models.CharField(max_length=10, unique=True)
    created_by = models.ForeignKey(
        Administrator,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_languages",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"

    def __str__(self):
        return str(self.name)


class Level(models.Model):
    """CEFR proficiency level scoped to a language."""

    language = models.ForeignKey(
        Language, on_delete=models.CASCADE, related_name="levels"
    )
    code = models.CharField(max_length=10)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default="")
    display_order = models.IntegerField()
    created_by_admin = models.ForeignKey(
        Administrator,
        on_delete=models.PROTECT,
        related_name="created_levels",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["language", "display_order"]
        constraints = [
            models.UniqueConstraint(
                fields=["language", "code"], name="uniq_level_language_code"
            ),
            models.UniqueConstraint(
                fields=["language", "display_order"],
                name="uniq_level_language_order",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.language.code.upper()} - {self.code} ({self.name})"

    def __str__(self):
        return str(self.code)


class Unit(models.Model):
    """Thematic learning unit within a CEFR level."""

    level = models.ForeignKey(Level, on_delete=models.CASCADE, related_name="units")
    title = models.CharField(max_length=150)
    order_index = models.IntegerField()
    objective = models.TextField(blank=True, default="")
    created_by_admin = models.ForeignKey(
        Administrator,
        on_delete=models.PROTECT,
        related_name="created_units",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["level", "order_index"]
        constraints = [
            models.UniqueConstraint(
                fields=["level", "order_index"], name="uniq_unit_level_order"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.level.code} · {self.title}"

    def __str__(self):
        return str(self.title)


class Lesson(models.Model):
    """Base guided lesson belonging to a unit."""

    unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name="lessons")
    title = models.CharField(max_length=150)
    order_index = models.IntegerField()
    learning_objective = models.TextField()
    created_by_admin = models.ForeignKey(
        Administrator,
        on_delete=models.PROTECT,
        related_name="created_lessons",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["unit", "order_index"]
        constraints = [
            models.UniqueConstraint(
                fields=["unit", "order_index"], name="uniq_lesson_unit_order"
            ),
        ]

    @property
    def lesson_type(self) -> str:
        if hasattr(self, "vocabularylesson"):
            return "vocabulary"
        if hasattr(self, "grammarlesson"):
            return "grammar"
        if hasattr(self, "roleplaylesson"):
            return "roleplay"
        return "base"

    def __str__(self) -> str:
        return f"{self.unit.title} - {self.title}"

    def __str__(self):
        return str(self.title)


class RoleplayScenario(models.Model):
    """Conversational scenario definition for an Integrative Roleplay lesson."""

    scenario_title = models.CharField(max_length=150)
    character_role = models.CharField(max_length=100)
    roleplay_context = models.TextField()
    admin = models.ForeignKey(
        Administrator,
        on_delete=models.PROTECT,
        related_name="created_roleplay_scenarios",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.scenario_title} ({self.character_role})"


class VocabularyLesson(Lesson):
    """Guided lesson focused on target vocabulary and context."""

    topics = models.ManyToManyField(
        "VocabularyTopic",
        through="VocabularyLessonTopic",
        related_name="vocabulary_lessons",
    )


class GrammarLesson(Lesson):
    """Guided lesson focused on target grammatical rules."""

    topics = models.ManyToManyField(
        "GrammarTopic",
        through="GrammarLessonTopic",
        related_name="grammar_lessons",
    )


class RoleplayLesson(Lesson):
    """Guided lesson applying vocabulary and grammar in a roleplay scenario."""

    roleplay_scenario = models.OneToOneField(
        RoleplayScenario,
        on_delete=models.CASCADE,
        related_name="roleplay_lesson",
    )
    topics = models.ManyToManyField(
        "Topic",
        through="RoleplayLessonTopic",
        related_name="roleplay_lessons",
    )


# ==========================================
# 3. CONTENIDO PEDAGÓGICO Y CATEGORÍAS
# ==========================================


class Topic(models.Model):
    """Abstract pedagogical topic managed by administrators."""

    name = models.CharField(max_length=150)
    admin = models.ForeignKey(
        Administrator,
        on_delete=models.PROTECT,
        related_name="created_topics",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.name


class VocabularyTopic(Topic):
    """Target vocabulary item with definition and example sentence."""

    word = models.CharField(max_length=100)
    definition = models.TextField(blank=True, default="")
    example_sentence = models.TextField(blank=True, default="")

    def __str__(self) -> str:
        return f"{self.word} ({self.name})"


class GrammarTopic(Topic):
    """Target grammar rule with structural formula."""

    rule_name = models.CharField(max_length=150)
    structure_formula = models.CharField(max_length=255)

    def __str__(self) -> str:
        return self.rule_name


class VocabularyLessonTopic(models.Model):
    vocabulary_topic = models.ForeignKey(
        VocabularyTopic,
        on_delete=models.CASCADE,
        related_name="lesson_links",
    )
    vocabulary_lesson = models.ForeignKey(
        VocabularyLesson,
        on_delete=models.CASCADE,
        related_name="topic_links",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["vocabulary_topic", "vocabulary_lesson"],
                name="uniq_vocab_topic_lesson",
            ),
        ]


class GrammarLessonTopic(models.Model):
    grammar_topic = models.ForeignKey(
        GrammarTopic,
        on_delete=models.CASCADE,
        related_name="lesson_links",
    )
    grammar_lesson = models.ForeignKey(
        GrammarLesson,
        on_delete=models.CASCADE,
        related_name="topic_links",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["grammar_topic", "grammar_lesson"],
                name="uniq_grammar_topic_lesson",
            ),
        ]


class RoleplayLessonTopic(models.Model):
    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        related_name="roleplay_links",
    )
    roleplay_lesson = models.ForeignKey(
        RoleplayLesson,
        on_delete=models.CASCADE,
        related_name="topic_links",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["topic", "roleplay_lesson"],
                name="uniq_roleplay_topic_lesson",
            ),
        ]


class InterestCategory(models.Model):
    """Curated topic category for free conversation mode (ADR-01, FR27, FR31)."""

    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True, default="")
    language = models.ForeignKey(
        Language,
        on_delete=models.CASCADE,
        related_name="interest_categories",
    )
    created_by_admin = models.ForeignKey(
        Administrator,
        on_delete=models.PROTECT,
        related_name="created_interest_categories",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Interest categories"

    def __str__(self) -> str:
        return self.name


class InterestCategoryVocabulary(models.Model):
    """Maps target vocabulary words to an InterestCategory and CEFR Level (FR29, FR32)."""

    interest_category = models.ForeignKey(
        InterestCategory,
        on_delete=models.CASCADE,
        related_name="vocabulary_mappings",
    )
    vocabulary_topic = models.ForeignKey(
        VocabularyTopic,
        on_delete=models.CASCADE,
        related_name="category_mappings",
    )
    level = models.ForeignKey(
        Level,
        on_delete=models.CASCADE,
        related_name="category_vocabularies",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["interest_category", "vocabulary_topic", "level"],
                name="uniq_category_vocab_level",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.interest_category.name} [{self.level.code}]: {self.vocabulary_topic.word}"


# ==========================================
# 4. EVALUACIÓN Y AVANCE (ADR-03 HÍBRIDO)
# ==========================================


class Exam(models.Model):
    """Exam template containing scoring thresholds and questions."""

    max_score = models.IntegerField(default=100)
    passing_score = models.IntegerField(default=70)
    created_by = models.ForeignKey(
        Administrator,
        on_delete=models.PROTECT,
        related_name="created_exams",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Exam #{self.pk} (max {self.max_score})"

    def __str__(self):
        return str(self.title)

class LessonExam(models.Model):
    """Predefined exam attached to a Vocabulary or Grammar lesson (US11)."""

    exam = models.OneToOneField(
        Exam, on_delete=models.CASCADE, related_name="lesson_exam"
    )
    lesson = models.OneToOneField(
        Lesson, on_delete=models.CASCADE, related_name="lesson_exam"
    )

    def __str__(self) -> str:
        return f"LessonExam: {self.lesson.title}"

    def __str__(self):
        return str(self.codename)

class DiagnosticExam(models.Model):
    """Placement exam template for determining a learner's CEFR level (US05a)."""

    exam = models.OneToOneField(
        Exam, on_delete=models.CASCADE, related_name="diagnostic_exam"
    )
    language = models.ForeignKey(
        Language,
        on_delete=models.CASCADE,
        related_name="diagnostic_exams",
    )

    def __str__(self) -> str:
        return f"DiagnosticExam ({self.language.name})"

    def __str__(self):
        return str(self.codename)


class Question(models.Model):
    """Extensible question model supporting open and multiple-choice items (NFR21)."""

    class QuestionType(models.TextChoices):
        OPEN = "open", "Open"
        MULTIPLE_CHOICE = "multiple_choice", "Multiple Choice"
        VOICE = "voice", "Voice"

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="questions")
    question_type = models.CharField(
        max_length=30,
        choices=QuestionType.choices,
        default=QuestionType.OPEN,
    )
    prompt_text = models.TextField()
    expected_answer = models.TextField()
    options = models.JSONField(null=True, blank=True)
    order_index = models.IntegerField(default=1)

    class Meta:
        ordering = ["exam", "order_index"]

    def __str__(self) -> str:
        return f"Q{self.order_index} (Exam #{self.exam_id})"


class LessonExamResult(models.Model):
    """Individual learner attempt and score on a LessonExam."""

    lesson_exam = models.ForeignKey(
        LessonExam,
        on_delete=models.CASCADE,
        related_name="results",
    )
    learner = models.ForeignKey(
        Learner,
        on_delete=models.CASCADE,
        related_name="lesson_exam_results",
    )
    score = models.FloatField()
    approved = models.BooleanField()
    feedback = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        status = "Aprobado" if self.approved else "Reprobado"
        return f"{self.learner.user.email} - {self.score} ({status})"


class DiagnosticExamResult(models.Model):
    """Placement exam result assessing a learner's CEFR level."""

    diagnostic_exam = models.ForeignKey(
        DiagnosticExam,
        on_delete=models.CASCADE,
        related_name="results",
    )
    learner = models.ForeignKey(
        Learner,
        on_delete=models.CASCADE,
        related_name="diagnostic_exam_results",
    )
    score = models.FloatField(null=True, blank=True)
    level_assessed = models.ForeignKey(
        Level,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="diagnostic_results",
    )
    feedback = models.TextField(blank=True, default="")
    skill_breakdown = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        level_code = self.level_assessed.code if self.level_assessed else "Pendiente"
        return f"{self.learner.user.email} -> {level_code}"


class Advancement(models.Model):
    """Completed lesson record per learner supporting both Exam and Roleplay approval (ADR-03)."""

    learner = models.ForeignKey(
        Learner, on_delete=models.CASCADE, related_name="advancements"
    )
    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="advancements"
    )
    lesson_exam_result = models.OneToOneField(
        LessonExamResult,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="advancement",
    )
    evaluation_score = models.FloatField(null=True, blank=True)
    feedback = models.TextField(blank=True, default="")
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["learner", "lesson"], name="uniq_advancement_learner_lesson"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.learner.user.email} completó {self.lesson.title}"


# ==========================================
# 5. PROVEEDORES DE IA Y CONEXIONES (ADR-04 / ADR-06)
# ==========================================

    def __str__(self):
        return str(self.prompt_text)


class AIProvider(models.Model):
    """External AI vendor (Gemini active initially; extensible for others)."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=50, unique=True)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.name


class AIModel(models.Model):
    """Base AI model catalog entry."""

    name = models.CharField(max_length=100)
    model_identifier = models.CharField(max_length=120, unique=True)
    provider = models.ForeignKey(
        AIProvider, on_delete=models.CASCADE, related_name="models"
    )
    release_year = models.IntegerField()
    is_active = models.BooleanField(default=True)
    supported_languages = models.ManyToManyField(
        Language,
        through="AISupportedLanguage",
        related_name="ai_models",
    )

    def __str__(self) -> str:
        return f"{self.provider.name}: {self.name}"


class AISupportedLanguage(models.Model):
    language = models.ForeignKey(
        Language, on_delete=models.CASCADE, related_name="model_links"
    )
    model = models.ForeignKey(
        AIModel, on_delete=models.CASCADE, related_name="language_links"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["language", "model"], name="uniq_ai_supported_lang"
            ),
        ]

    def __str__(self):
        return str(self.name)


class LLM(AIModel):
    context_window = models.IntegerField()
    reasoning = models.BooleanField(default=False)
    parameters = models.CharField(max_length=100, blank=True, default="")


class TTS(AIModel):
    speaking_speed = models.FloatField(default=1.0)


class Voice(models.Model):
    tts = models.ForeignKey(TTS, on_delete=models.CASCADE, related_name="voices")
    name = models.CharField(max_length=100)
    quality = models.CharField(max_length=50)

    def __str__(self) -> str:
        return f"{self.name} ({self.quality})"


class STT(AIModel):
    word_error_rate = models.FloatField(default=0.0)
    character_error_rate = models.FloatField(default=0.0)


class AIConnection(models.Model):
    """Per-learner provider configuration, token quota, and optional encrypted BYOK key (ADR-04)."""

    provider = models.ForeignKey(
        AIProvider, on_delete=models.CASCADE, related_name="connections"
    )
    learner = models.ForeignKey(
        Learner, on_delete=models.CASCADE, related_name="ai_connections"
    )
    available_tokens = models.IntegerField(default=50000)
    api_key_encrypted = models.TextField(blank=True, default="")
    is_selected = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "learner"], name="uniq_ai_conn_provider_learner"
            ),
        ]

    @property
    def has_custom_api_key(self) -> bool:
        return bool(self.api_key_encrypted)

    def set_api_key(self, raw_key: str) -> None:
        self.api_key_encrypted = encrypt_secret(raw_key)

    def get_api_key(self) -> str:
        return decrypt_secret(self.api_key_encrypted)

    def __str__(self) -> str:
        return f"{self.learner.user.email} -> {self.provider.name} ({self.available_tokens} tokens)"


# ==========================================
# 6. SESIONES Y TURNOS DE CONVERSACIÓN
# ==========================================


class Session(models.Model):
    """Base conversational learning session (text-only footprint <= 50 KB, NFR02)."""

    learner = models.ForeignKey(
        Learner, on_delete=models.CASCADE, related_name="sessions"
    )
    finished = models.BooleanField(default=False)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    feedback = models.TextField(blank=True, default="")
    evaluation_score = models.FloatField(null=True, blank=True)
    vocabulary_summary = models.JSONField(null=True, blank=True)

    def __str__(self) -> str:
        return f"Session #{self.pk} ({self.learner.user.email})"


class PracticeSession(Session):
    """Guided lesson conversation session."""

    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="practice_sessions"
    )


class FreeSession(Session):
    """Free conversation session anchored to an InterestCategory (ADR-01)."""

    interest_category = models.ForeignKey(
        InterestCategory,
        on_delete=models.PROTECT,
        related_name="free_sessions",
    )
    topics = models.ManyToManyField(
        Topic,
        through="FreeConversationTopic",
        related_name="free_sessions",
    )


class FreeConversationTopic(models.Model):
    topic = models.ForeignKey(
        Topic, on_delete=models.CASCADE, related_name="free_session_links"
    )
    free_session = models.ForeignKey(
        FreeSession,
        on_delete=models.CASCADE,
        related_name="topic_links",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["topic", "free_session"],
                name="uniq_free_session_topic",
            ),
        ]


class LearnerTurn(models.Model):
    """Transcribed learner speech turn (audio discarded after STT for NFR02)."""

    stt = models.ForeignKey(
        STT, on_delete=models.SET_NULL, null=True, blank=True, related_name="turns"
    )
    transcription = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"LearnerTurn #{self.pk}"


class AITurn(models.Model):
    """AI tutor generated response turn."""

    tts = models.ForeignKey(
        TTS, on_delete=models.SET_NULL, null=True, blank=True, related_name="turns"
    )
    llm = models.ForeignKey(
        LLM, on_delete=models.SET_NULL, null=True, blank=True, related_name="turns"
    )
    generated_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"AITurn #{self.pk}"


class ConversationTurn(models.Model):
    """Ordered dialogue turn pairing optional learner and AI turns."""

    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="turns")
    learner_turn = models.OneToOneField(
        LearnerTurn,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="conversation_turn",
    )
    ai_turn = models.OneToOneField(
        AITurn,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="conversation_turn",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["session", "created_at"]


# ==========================================
# 7. MODERACIÓN Y AUDITORÍA (NFR13–NFR16)
# ==========================================


class ModerationReport(models.Model):
    """Flags inappropriate conversations and tracks administrator review (NFR15, NFR16)."""

    session = models.ForeignKey(
        Session,
        on_delete=models.CASCADE,
        related_name="moderation_reports",
    )
    learner = models.ForeignKey(
        Learner,
        on_delete=models.CASCADE,
        related_name="moderation_reports",
    )
    reason = models.CharField(max_length=255)
    excerpt = models.TextField(blank=True, default="")
    resolved = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(
        Administrator,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_reports",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f"Report #{self.pk} ({self.learner.user.email})"


class AdminAuditLog(models.Model):
    """Tracks administrator curriculum/user changes with 24h rollback support (NFR13, NFR14)."""

    class Action(models.TextChoices):
        CREATE = "create", "Create"
        UPDATE = "update", "Update"
        DELETE = "delete", "Delete"
        REORDER = "reorder", "Reorder"
        MODERATE = "moderate", "Moderate"

    admin = models.ForeignKey(
        Administrator,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=20, choices=Action.choices)
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=64)
    previous_state = models.JSONField(null=True, blank=True)
    new_state = models.JSONField(null=True, blank=True)
    rolled_back = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def can_rollback(self) -> bool:
        if self.rolled_back:
            return False
        return (timezone.now() - self.created_at) <= timedelta(hours=24)

    def __str__(self) -> str:
        return f"{self.action.upper()} {self.model_name}#{self.object_id}"
