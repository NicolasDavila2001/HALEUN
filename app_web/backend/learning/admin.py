from django.contrib import admin
from .models import (
        Language,
        Unit,
        Level,
        VocabularyLesson,
        GrammarLesson,
        RoleplayLesson,
        DiagnosticExam,
        LessonExam,
        Question,
        Topic, 
        VocabularyTopic,
        GrammarTopic,
        RoleplayScenario,
)

class TopicInline(admin.TabularInline):
    model = Topic
    extra = 1


class VocabularyTopicInline(admin.TabularInline):
    model = VocabularyTopic
    extra = 1


class GrammarTopicInline(admin.TabularInline):
    model = GrammarTopic
    extra = 1


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 2


class VocabularyLessonAdmin(admin.ModelAdmin):
    inline = [VocabularyTopicInline]


class GrammarLessonAdmin(admin.ModelAdmin):
    inline = [GrammarTopicInline]


class RoleplayLessonAdmin(admin.ModelAdmin):
    inline = [TopicInline]


class LessonExamAdmin(admin.ModelAdmin):
    inline = [Question]


class DiagnosticExamAdmin(admin.ModelAdmin):
    inline = [Question]

admin.site.register(Language)
admin.site.register(Level)
admin.site.register(Unit)
admin.site.register(VocabularyLesson, VocabularyLessonAdmin)
admin.site.register(GrammarLesson, GrammarLessonAdmin)
admin.site.register(RoleplayLesson, RoleplayLessonAdmin)
admin.site.register(RoleplayScenario)
admin.site.register(DiagnosticExam, DiagnosticExamAdmin)
admin.site.register(LessonExam, LessonExamAdmin)
admin.site.register(VocabularyTopic)
admin.site.register(GrammarTopic)
admin.site.register(Topic)


