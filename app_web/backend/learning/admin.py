from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import (
    AdminAuditLog,
    Administrator,
    Advancement,
    AIConnection,
    AIModel,
    AIProvider,
    AISupportedLanguage,
    AITurn,
    ConversationTurn,
    DiagnosticExam,
    DiagnosticExamResult,
    Exam,
    FreeConversationTopic,
    FreeSession,
    GrammarLesson,
    GrammarLessonTopic,
    GrammarTopic,
    InterestCategory,
    InterestCategoryVocabulary,
    Language,
    Learner,
    LearnerTurn,
    Lesson,
    LessonExam,
    LessonExamResult,
    Level,
    LLM,
    ModerationReport,
    PracticeSession,
    Question,
    RoleplayLesson,
    RoleplayLessonTopic,
    RoleplayScenario,
    Session,
    STT,
    Topic,
    TTS,
    Unit,
    User,
    VocabularyLesson,
    VocabularyLessonTopic,
    VocabularyTopic,
    Voice,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'username', 'name', 'is_staff', 'is_active', 'is_restricted', 'created_at')
    list_filter = ('is_staff', 'is_active', 'is_restricted')
    search_fields = ('email', 'username', 'name')
    ordering = ('email',)
    fieldsets = BaseUserAdmin.fieldsets + (
        ('HALEUN Profile', {'fields': ('name', 'is_restricted')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('HALEUN Profile', {'fields': ('email', 'name')}),
    )


admin.site.register([
    Administrator,
    Learner,
    Language,
    Level,
    Unit,
    Lesson,
    RoleplayScenario,
    VocabularyLesson,
    GrammarLesson,
    RoleplayLesson,
    Topic,
    VocabularyTopic,
    GrammarTopic,
    VocabularyLessonTopic,
    GrammarLessonTopic,
    RoleplayLessonTopic,
    InterestCategory,
    InterestCategoryVocabulary,
    Exam,
    LessonExam,
    DiagnosticExam,
    Question,
    LessonExamResult,
    DiagnosticExamResult,
    Advancement,
    AIProvider,
    AIModel,
    AISupportedLanguage,
    LLM,
    TTS,
    Voice,
    STT,
    AIConnection,
    Session,
    PracticeSession,
    FreeSession,
    FreeConversationTopic,
    LearnerTurn,
    AITurn,
    ConversationTurn,
    ModerationReport,
    AdminAuditLog,
])
