from django.utils import timezone

from ..models import (
    Advancement,
    AITurn,
    ConversationTurn,
    FreeSession,
    LearnerTurn,
    PracticeSession,
    Session,
)
from .curriculum import can_access_lesson, complete_lesson
from .lesson_evaluation import evaluate_lesson_session


def start_lesson_session(learner, lesson) -> PracticeSession:
    if learner.level_id is None:
        raise ValueError('Debes tener un nivel asignado para iniciar una lección.')
    if lesson.unit.level_id != learner.level_id:
        raise PermissionError('La lección no pertenece a tu nivel actual.')
    if not can_access_lesson(learner, lesson):
        raise PermissionError('Debes completar la lección anterior.')

    return PracticeSession.objects.create(learner=learner, lesson=lesson)


def start_free_session(learner, category) -> FreeSession:
    if learner.level_id is None:
        raise ValueError('Debes tener un nivel asignado para la conversación libre.')
    if category.language_id != learner.level.language_id:
        raise PermissionError(
            'La categoría no pertenece al idioma de tu nivel actual.'
        )

    return FreeSession.objects.create(
        learner=learner,
        interest_category=category,
    )


def resolve_session(session):
    if isinstance(session, (PracticeSession, FreeSession)):
        return session

    practice_session = getattr(session, 'practicesession', None)
    if practice_session is not None:
        return practice_session

    free_session = getattr(session, 'freesession', None)
    if free_session is not None:
        return free_session

    raise ValueError('Unsupported conversation session type.')


def get_session_for_learner(learner, session_id: int) -> Session | None:
    return (
        Session.objects.select_related(
            'practicesession__lesson__unit__level__language',
            'freesession__interest_category__language',
        )
        .filter(pk=session_id, learner=learner)
        .first()
    )


def session_history(session, limit: int = 10) -> list[dict]:
    turns = list(
        session.turns.select_related('learner_turn', 'ai_turn')
        .order_by('-created_at')[:limit]
    )
    turns.reverse()

    history = []
    for turn in turns:
        if turn.learner_turn and turn.learner_turn.transcription:
            history.append(
                {
                    'role': 'user',
                    'content': turn.learner_turn.transcription,
                }
            )
        if turn.ai_turn and turn.ai_turn.generated_text:
            history.append(
                {
                    'role': 'assistant',
                    'content': turn.ai_turn.generated_text,
                }
            )

    return history


def persist_turn(session, learner_text: str, tutor_text: str) -> ConversationTurn:
    learner_turn = LearnerTurn.objects.create(transcription=learner_text)
    ai_turn = AITurn.objects.create(generated_text=tutor_text)
    return ConversationTurn.objects.create(
        session=session,
        learner_turn=learner_turn,
        ai_turn=ai_turn,
    )


def finish_session(session):
    resolved = resolve_session(session)

    if isinstance(resolved, PracticeSession):
        existing = Advancement.objects.filter(
            learner=resolved.learner,
            lesson=resolved.lesson,
        ).first()
        if resolved.finished:
            return resolved, existing

        evaluation = evaluate_lesson_session(resolved)
        score = evaluation['score']
        feedback = evaluation['feedback']
        advancement = complete_lesson(
            resolved.learner,
            resolved.lesson,
            score,
            feedback,
        )
        resolved.evaluation_score = score
        resolved.feedback = feedback
        resolved.finished = True
        resolved.completed_at = timezone.now()
        resolved.save(
            update_fields=[
                'evaluation_score',
                'feedback',
                'finished',
                'completed_at',
            ]
        )
        return resolved, advancement

    if resolved.finished:
        return resolved, None

    resolved.finished = True
    resolved.completed_at = timezone.now()
    resolved.save(update_fields=['finished', 'completed_at'])
    return resolved, None
