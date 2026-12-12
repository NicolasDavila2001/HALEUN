from dataclasses import dataclass

from django.conf import settings
from django.db.models import QuerySet

from ..models import (
    Advancement,
    DiagnosticExam,
    Exam,
    Learner,
    Lesson,
    Level,
    Option,
    UnitExam,
)

COMPLETED = 'completed'
AVAILABLE = 'available'
LOCKED = 'locked'


@dataclass(frozen=True)
class ExamScore:
    correct_count: int
    total_questions: int
    score: float
    approved: bool


def lessons_for_level(level: Level | None) -> QuerySet[Lesson]:
    if level is None:
        return Lesson.objects.none()
    return (
        Lesson.objects.filter(unit__level=level)
        .select_related(
            'unit',
            'unit__level',
            'unit__level__language',
            'vocabularylesson',
            'grammarlesson',
            'roleplaylesson',
            'roleplaylesson__roleplay_scenario',
        )
        .order_by('unit__order_index', 'order_index')
    )


def completed_lesson_ids(learner: Learner | None) -> set[int]:
    if learner is None:
        return set()
    return set(
        Advancement.objects.filter(learner=learner).values_list('lesson_id', flat=True)
    )


def lesson_statuses(
    learner: Learner | None,
    level: Level | None = None,
) -> dict[int, str]:
    if level is None and learner is not None:
        level = learner.level

    completed = completed_lesson_ids(learner)
    statuses: dict[int, str] = {}
    unlocked = True

    for lesson in lessons_for_level(level):
        if lesson.pk in completed:
            statuses[lesson.pk] = COMPLETED
        elif unlocked:
            statuses[lesson.pk] = AVAILABLE
            unlocked = False
        else:
            statuses[lesson.pk] = LOCKED

    return statuses


def can_access_lesson(learner: Learner | None, lesson: Lesson) -> bool:
    if learner is None or learner.level_id is None:
        return False
    if lesson.unit.level_id != learner.level_id:
        return False
    status = lesson_statuses(learner, lesson.unit.level).get(lesson.pk)
    return status in {AVAILABLE, COMPLETED}


def complete_lesson(
    learner: Learner,
    lesson: Lesson,
    evaluation_score: float,
    feedback: str = '',
) -> Advancement:
    passing_score = float(getattr(settings, 'LESSON_PASSING_SCORE', 70))
    if evaluation_score < passing_score:
        raise ValueError(
            f'La evaluación debe ser mayor o igual a {passing_score:g} para completar la lección.'
        )

    advancement, _ = Advancement.objects.update_or_create(
        learner=learner,
        lesson=lesson,
        defaults={
            'evaluation_score': evaluation_score,
            'feedback': feedback,
        },
    )
    return advancement


def accessible_exams(learner: Learner | None) -> list[Exam]:
    exams: list[Exam] = []

    if learner is not None and learner.level_id is not None:
        exams.extend(
            UnitExam.objects.filter(unit__level_id=learner.level_id)
            .select_related('unit', 'unit__level', 'unit__level__language')
            .order_by('unit__order_index', 'id')
        )
        diagnostics = DiagnosticExam.objects.filter(
            language_id=learner.level.language_id
        ).select_related('language').order_by('language__name', 'id')
    else:
        diagnostics = DiagnosticExam.objects.select_related('language').order_by(
            'language__name', 'id'
        )

    exams.extend(diagnostics)
    return exams


def can_access_exam(learner: Learner | None, exam: Exam) -> bool:
    if learner is None:
        return False

    if isinstance(exam, UnitExam):
        return (
            learner.level_id is not None
            and exam.unit.level_id == learner.level_id
        )

    if isinstance(exam, DiagnosticExam):
        if learner.level_id is None:
            return True
        return exam.language_id == learner.level.language_id

    return False


def get_exam_by_id(exam_id: int) -> Exam | None:
    unit_exam = (
        UnitExam.objects.select_related(
            'unit', 'unit__level', 'unit__level__language'
        )
        .filter(pk=exam_id)
        .first()
    )
    if unit_exam is not None:
        return unit_exam

    return (
        DiagnosticExam.objects.select_related('language')
        .filter(pk=exam_id)
        .first()
    )


def score_exam(exam: Exam, answers: dict[int, int]) -> ExamScore:
    total_questions = exam.questions.count()
    correct_by_question = dict(
        Option.objects.filter(
            question__exam=exam,
            correct=True,
        ).values_list('question_id', 'pk')
    )

    correct_count = 0
    for question_id, option_id in answers.items():
        if correct_by_question.get(question_id) == option_id:
            correct_count += 1

    max_score = exam.max_score or 0
    score = (
        round((correct_count / total_questions) * max_score, 2)
        if total_questions
        else 0.0
    )
    approved = score >= (exam.passing_score or 0)

    return ExamScore(
        correct_count=correct_count,
        total_questions=total_questions,
        score=score,
        approved=approved,
    )


def diagnostic_level_for_score(
    exam: DiagnosticExam,
    score: float,
) -> Level | None:
    max_score = exam.max_score or 0
    percentage = (score / max_score) * 100 if max_score else 0

    levels = list(
        Level.objects.filter(language=exam.language).order_by('display_order')
    )
    if not levels:
        return None

    levels_by_code = {level.code: level for level in levels}
    thresholds = getattr(settings, 'DIAGNOSTIC_LEVEL_THRESHOLDS', [])
    selected = None

    for threshold, code in sorted(thresholds):
        if percentage >= threshold and code in levels_by_code:
            selected = levels_by_code[code]

    if selected is not None:
        return selected

    index = min(int(percentage / 100 * len(levels)), len(levels) - 1)
    return levels[index]
