import base64
import logging

import requests
from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import InterestCategory, Lesson
from .permissions import IsLearner
from .serializers import (
    ConversationSessionSummarySerializer,
    ConversationStartSerializer,
    ConversationTurnSerializer,
    InterestCategorySerializer,
)
from .services.conversation import ConversationService
from .services.conversation_sessions import (
    finish_session,
    get_session_for_learner,
    persist_turn,
    resolve_session,
    session_history,
    start_free_session,
    start_lesson_session,
)
from .services.prompts import build_conversation_prompt

logger = logging.getLogger(__name__)


class ConversationStartView(APIView):
    permission_classes = [IsLearner]

    def post(self, request):
        serializer = ConversationStartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        learner = request.user.learner

        try:
            if data['mode'] == ConversationStartSerializer.MODE_LESSON:
                lesson = (
                    Lesson.objects.select_related('unit', 'unit__level')
                    .filter(pk=data['lesson_id'])
                    .first()
                )
                if lesson is None:
                    return Response(
                        {'detail': 'Lección no encontrada.'},
                        status=status.HTTP_404_NOT_FOUND,
                    )
                session = start_lesson_session(learner, lesson)
            else:
                category = (
                    InterestCategory.objects.select_related('language')
                    .filter(pk=data['interest_category_id'])
                    .first()
                )
                if category is None:
                    return Response(
                        {'detail': 'Categoría no encontrada.'},
                        status=status.HTTP_404_NOT_FOUND,
                    )
                session = start_free_session(learner, category)
        except PermissionError as error:
            return Response(
                {'detail': str(error)},
                status=status.HTTP_403_FORBIDDEN,
            )
        except ValueError as error:
            return Response(
                {'detail': str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            ConversationSessionSummarySerializer(session).data,
            status=status.HTTP_201_CREATED,
        )


class ConversationTurnView(APIView):
    permission_classes = [IsLearner]
    parser_classes = [MultiPartParser]

    def post(self, request):
        serializer = ConversationTurnSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        learner = request.user.learner
        session = get_session_for_learner(learner, data['session_id'])
        if session is None:
            return Response(
                {'detail': 'Sesión de conversación no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        resolved = resolve_session(session)
        if resolved.finished:
            return Response(
                {'detail': 'La sesión de conversación ya finalizó.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        instruction = build_conversation_prompt(resolved)
        history = session_history(resolved)
        service = ConversationService(learner=learner)

        try:
            result = service.process_turn(
                audio=data['audio'],
                system_instruction=instruction,
                history=history,
            )
        except ValueError as error:
            return Response(
                {'detail': str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except requests.exceptions.Timeout:
            logger.exception('Conversation inference timed out')
            return Response(
                {'detail': 'Inference service timed out during STT, LLM, or TTS'},
                status=status.HTTP_504_GATEWAY_TIMEOUT,
            )
        except (requests.exceptions.RequestException, RuntimeError):
            logger.exception('Conversation processing failed')
            return Response(
                {'detail': 'Inference service unavailable'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        persist_turn(
            resolved,
            result['learner_text'],
            result['tutor_text'],
        )

        return Response(
            {
                'session_id': session.pk,
                'learner_text': result['learner_text'],
                'tutor_text': result['tutor_text'],
                'tutor_audio': base64.b64encode(
                    result['tutor_audio']
                ).decode('ascii'),
                'audio_content_type': 'audio/wav',
            },
            status=status.HTTP_200_OK,
            headers={'Cache-Control': 'no-store'},
        )


class ConversationFinishView(APIView):
    permission_classes = [IsLearner]

    def post(self, request, pk):
        learner = request.user.learner
        session = get_session_for_learner(learner, pk)
        if session is None:
            return Response(
                {'detail': 'Sesión de conversación no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            resolved, advancement = finish_session(session)
        except requests.exceptions.Timeout:
            logger.exception('Lesson evaluation timed out')
            return Response(
                {'detail': 'La evaluación tardó demasiado. Intenta nuevamente.'},
                status=status.HTTP_504_GATEWAY_TIMEOUT,
            )
        except (requests.exceptions.RequestException, RuntimeError):
            logger.exception('Lesson evaluation failed')
            return Response(
                {'detail': 'No fue posible evaluar la lección.'},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        serializer = ConversationSessionSummarySerializer(
            resolved,
            context={'advancement': advancement},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class InterestCategoryListView(APIView):
    permission_classes = [IsLearner]

    def get(self, request):
        learner = request.user.learner
        if learner.level_id is None:
            return Response([], status=status.HTTP_200_OK)

        categories = InterestCategory.objects.filter(
            language_id=learner.level.language_id
        ).order_by('name')
        serializer = InterestCategorySerializer(
            categories,
            many=True,
            context={'learner': learner},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)
