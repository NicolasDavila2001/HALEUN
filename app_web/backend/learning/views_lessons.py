from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Lesson
from .permissions import IsLearner
from .serializers import (
    AdvancementSerializer,
    LessonCompleteSerializer,
    LessonDetailSerializer,
    LessonSummarySerializer,
)
from .services.curriculum import (
    can_access_lesson,
    complete_lesson,
    lesson_statuses,
    lessons_for_level,
)

LESSON_TYPES = {'vocabulary', 'grammar', 'roleplay'}
LESSON_STATUSES = {'completed', 'available', 'locked'}


class LessonListView(APIView):
    permission_classes = [IsLearner]

    def get(self, request):
        learner = request.user.learner
        level = learner.level
        if level is None:
            return Response([], status=status.HTTP_200_OK)

        queryset = lessons_for_level(level)

        unit_id = request.query_params.get('unit')
        if unit_id:
            try:
                unit_id = int(unit_id)
            except (TypeError, ValueError):
                return Response(
                    {'detail': 'El parámetro unit debe ser un entero.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            queryset = queryset.filter(unit_id=unit_id)

        lesson_type = request.query_params.get('type')
        if lesson_type and lesson_type not in LESSON_TYPES:
            return Response(
                {'detail': 'El parámetro type no es válido.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        requested_status = request.query_params.get('status')
        if requested_status and requested_status not in LESSON_STATUSES:
            return Response(
                {'detail': 'El parámetro status no es válido.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        statuses = lesson_statuses(learner, level)
        lessons = list(queryset)

        if lesson_type:
            lessons = [
                lesson for lesson in lessons if lesson.lesson_type == lesson_type
            ]

        if requested_status:
            lessons = [
                lesson
                for lesson in lessons
                if statuses.get(lesson.pk) == requested_status
            ]

        serializer = LessonSummarySerializer(
            lessons,
            many=True,
            context={'lesson_statuses': statuses},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class LessonDetailView(APIView):
    permission_classes = [IsLearner]

    def get(self, request, pk):
        learner = request.user.learner
        lesson = (
            Lesson.objects.select_related(
                'unit',
                'unit__level',
                'unit__level__language',
                'vocabularylesson',
                'grammarlesson',
                'roleplaylesson',
                'roleplaylesson__roleplay_scenario',
            )
            .prefetch_related(
                'vocabularylesson__topics',
                'grammarlesson__topics',
                'roleplaylesson__topics',
            )
            .filter(pk=pk)
            .first()
        )

        if lesson is None:
            return Response(
                {'detail': 'Lección no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if learner.level_id is None or lesson.unit.level_id != learner.level_id:
            return Response(
                {'detail': 'Lección no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not can_access_lesson(learner, lesson):
            return Response(
                {'detail': 'Debes completar la lección anterior.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        statuses = lesson_statuses(learner, lesson.unit.level)
        serializer = LessonDetailSerializer(
            lesson,
            context={'lesson_statuses': statuses},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class LessonCompleteView(APIView):
    permission_classes = [IsLearner]

    def post(self, request, pk):
        learner = request.user.learner
        lesson = (
            Lesson.objects.select_related('unit')
            .filter(pk=pk)
            .first()
        )

        if lesson is None:
            return Response(
                {'detail': 'Lección no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if learner.level_id is None or lesson.unit.level_id != learner.level_id:
            return Response(
                {'detail': 'Lección no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not can_access_lesson(learner, lesson):
            return Response(
                {'detail': 'Debes completar la lección anterior.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = LessonCompleteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            advancement = complete_lesson(
                learner,
                lesson,
                **serializer.validated_data,
            )
        except ValueError as error:
            return Response(
                {'detail': str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            AdvancementSerializer(advancement).data,
            status=status.HTTP_200_OK,
        )
