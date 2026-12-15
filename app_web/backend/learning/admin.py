from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet

from .models import (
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
    Level,
    LLM,
    ModerationReport,
    Option,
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
    UnitExam,
    UnitExamResult,
    User,
    VocabularyLesson,
    VocabularyLessonTopic,
    VocabularyTopic,
    Voice,
)


def _admin_profile(request):
    """Return the Administrator profile for the logged-in user, creating it if needed."""
    profile, _ = Administrator.objects.get_or_create(
        user=request.user,
        defaults={
            'department': 'Departamento de Lenguas Extranjeras',
            'association': 'Universidad Nacional de Colombia',
        },
    )
    return profile


class AdminOwnedAdmin(admin.ModelAdmin):
    """ModelAdmin that stamps the creator FK from the logged-in administrator."""

    owner_field = None

    def get_readonly_fields(self, request, obj=None):
        readonly = list(super().get_readonly_fields(request, obj))
        if self.owner_field and self.owner_field not in readonly:
            readonly.append(self.owner_field)
        return readonly

    def save_model(self, request, obj, form, change):
        if self.owner_field and getattr(obj, f'{self.owner_field}_id') is None:
            setattr(obj, self.owner_field, _admin_profile(request))
        super().save_model(request, obj, form, change)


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


@admin.register(Language)
class LanguageAdmin(AdminOwnedAdmin):
    owner_field = 'created_by'
    list_display = ('name', 'code')
    search_fields = ('name', 'code')
    readonly_fields = ('created_at',)


@admin.register(Level)
class LevelAdmin(AdminOwnedAdmin):
    owner_field = 'created_by_admin'
    list_display = ('code', 'name', 'language', 'display_order')
    list_filter = ('language',)
    search_fields = ('code', 'name')
    ordering = ('language', 'display_order')
    readonly_fields = ('created_at',)


class UniqueLessonOrderFormSet(BaseInlineFormSet):
    """Validate order_index uniqueness across the lesson inlines of a unit."""

    def clean(self):
        super().clean()
        if any(self.errors):
            return
        seen = getattr(self.instance, '_lesson_order_indexes', None)
        if seen is None:
            seen = {}
            self.instance._lesson_order_indexes = seen
        for form in self.forms:
            if self._should_delete_form(form):
                continue
            order_index = form.cleaned_data.get('order_index')
            if order_index is None:
                continue
            if order_index in seen:
                raise ValidationError(
                    'El índice de orden %(order_index)s está repetido entre '
                    'las lecciones de la unidad.'
                    % {'order_index': order_index}
                )
            seen[order_index] = True


class VocabularyLessonInline(admin.TabularInline):
    model = VocabularyLesson
    fk_name = 'unit'
    fields = ('title', 'order_index', 'learning_objective')
    extra = 1
    show_change_link = True
    formset = UniqueLessonOrderFormSet


class GrammarLessonInline(admin.TabularInline):
    model = GrammarLesson
    fk_name = 'unit'
    fields = ('title', 'order_index', 'learning_objective')
    extra = 1
    show_change_link = True
    formset = UniqueLessonOrderFormSet


class RoleplayLessonInline(admin.TabularInline):
    model = RoleplayLesson
    fk_name = 'unit'
    fields = ('title', 'order_index', 'learning_objective', 'roleplay_scenario')
    extra = 1
    show_change_link = True
    formset = UniqueLessonOrderFormSet


class UnitExamLinkForm(forms.ModelForm):
    class Meta:
        model = UnitExam
        fields = ('max_score', 'passing_score')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.initial['max_score'] = None
            self.initial['passing_score'] = None


class UnitExamLinkInline(admin.StackedInline):
    model = UnitExam
    form = UnitExamLinkForm
    fk_name = 'unit'
    fields = ('max_score', 'passing_score')
    extra = 1
    max_num = 1
    show_change_link = True


@admin.register(Unit)
class UnitAdmin(AdminOwnedAdmin):
    owner_field = 'created_by_admin'
    list_display = ('title', 'level', 'order_index')
    list_filter = ('level__language',)
    search_fields = ('title',)
    readonly_fields = ('created_at',)
    inlines = (
        VocabularyLessonInline,
        GrammarLessonInline,
        RoleplayLessonInline,
        UnitExamLinkInline,
    )

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for obj in instances:
            if isinstance(obj, Lesson) and obj.created_by_admin_id is None:
                obj.created_by_admin = _admin_profile(request)
            elif isinstance(obj, Exam) and obj.created_by_id is None:
                obj.created_by = _admin_profile(request)
            obj.save()
        for obj in formset.deleted_objects:
            obj.delete()
        formset.save_m2m()


class VocabularyLessonTopicInline(admin.TabularInline):
    model = VocabularyLessonTopic
    fk_name = 'vocabulary_lesson'
    fields = ('vocabulary_topic',)
    extra = 1


class GrammarLessonTopicInline(admin.TabularInline):
    model = GrammarLessonTopic
    fk_name = 'grammar_lesson'
    fields = ('grammar_topic',)
    extra = 1


class RoleplayLessonTopicInline(admin.TabularInline):
    model = RoleplayLessonTopic
    fk_name = 'roleplay_lesson'
    fields = ('topic',)
    extra = 1


@admin.register(VocabularyLesson)
class VocabularyLessonAdmin(AdminOwnedAdmin):
    owner_field = 'created_by_admin'
    inlines = (VocabularyLessonTopicInline,)
    list_display = ('title', 'unit', 'order_index')
    list_filter = ('unit__level__language',)
    search_fields = ('title',)
    readonly_fields = ('created_at',)


@admin.register(GrammarLesson)
class GrammarLessonAdmin(AdminOwnedAdmin):
    owner_field = 'created_by_admin'
    inlines = (GrammarLessonTopicInline,)
    list_display = ('title', 'unit', 'order_index')
    list_filter = ('unit__level__language',)
    search_fields = ('title',)
    readonly_fields = ('created_at',)


@admin.register(RoleplayLesson)
class RoleplayLessonAdmin(AdminOwnedAdmin):
    owner_field = 'created_by_admin'
    inlines = (RoleplayLessonTopicInline,)
    list_display = ('title', 'unit', 'order_index')
    list_filter = ('unit__level__language',)
    search_fields = ('title',)
    readonly_fields = ('created_at',)


class OptionInline(admin.TabularInline):
    model = Option
    fk_name = 'question'
    fields = ('text', 'correct')
    extra = 4


class QuestionInline(admin.TabularInline):
    model = Question
    fk_name = 'exam'
    fields = ('order_index', 'question_text')
    ordering = ('order_index',)
    extra = 1
    show_change_link = True


@admin.register(UnitExam)
class UnitExamAdmin(AdminOwnedAdmin):
    owner_field = 'created_by'
    inlines = (QuestionInline,)
    list_display = ('unit', 'max_score', 'passing_score', 'created_by')
    list_filter = ('unit__level__language',)
    search_fields = ('unit__title',)
    readonly_fields = ('created_at',)


@admin.register(DiagnosticExam)
class DiagnosticExamAdmin(AdminOwnedAdmin):
    owner_field = 'created_by'
    inlines = (QuestionInline,)
    list_display = ('language', 'max_score', 'passing_score', 'created_by')
    list_filter = ('language',)
    search_fields = ('language__name',)
    readonly_fields = ('created_at',)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    inlines = (OptionInline,)
    list_display = ('order_index', 'exam', 'question_text')
    list_filter = ('exam',)
    search_fields = ('question_text',)
    ordering = ('exam', 'order_index')

@admin.register(RoleplayScenario)
class RoleplayScenarioAdmin(AdminOwnedAdmin):
    owner_field = 'admin'
    list_display = ('scenario_title', 'character_role', 'roleplay_context')
    readonly_fields = ('created_at',)

