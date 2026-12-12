from django.db import transaction
from django.db.models import Prefetch
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    DiagnosticExam,
    DiagnosticExamResult,
    Option,
    Question,
    UnitExam,
    UnitExamResult,
)
from .permissions import IsLearner
from .serializers import (
    DiagnosticExamResultSerializer,
    ExamDetailSerializer,
    ExamSubmissionSerializer,
    ExamSummarySerializer,
    UnitExamResultSerializer,
)
from .services.curriculum import (
    accessible_exams,
    can_access_exam,
    diagnostic_level_for_score,
    get_exam_by_id,
    score_exam,
)


def _load_exam_with_questions(exam_id):
    exam = get_exam_by_id(exam_id)
    if exam is None:
        return None

    questions = Question.objects.order_by('order_index').prefetch_related(
        Prefetch('options', queryset=Option.objects.order_by('id'))
    )

    if isinstance(exam, UnitExam):
        queryset = UnitExam.objects.select_related(
            'unit', 'unit__level', 'unit__level__language'
        )
    else:
        queryset = DiagnosticExam.objects.select_related('language')

    return (
        queryset.filter(pk=exam.pk)
        .prefetch_related(Prefetch('questions', queryset=questions))
        .get()
    )


class ExamListView(APIView):
    permission_classes = [IsLearner]

    def get(self, request):
        learner = request.user.learner
        exams = accessible_exams(learner)
        serializer = ExamSummarySerializer(
            exams,
            many=True,
            context={'learner': learner},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class ExamDetailView(APIView):
    permission_classes = [IsLearner]

    def get(self, request, pk):
        learner = request.user.learner
        exam = _load_exam_with_questions(pk)

        if exam is None:
            return Response(
                {'detail': 'Examen no encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not can_access_exam(learner, exam):
            return Response(
                {'detail': 'Examen no disponible.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = ExamDetailSerializer(
            exam,
            context={'learner': learner},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class ExamSubmitView(APIView):
    permission_classes = [IsLearner]

    def post(self, request, pk):
        learner = request.user.learner
        exam = get_exam_by_id(pk)

        if exam is None:
            return Response(
                {'detail': 'Examen no encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not can_access_exam(learner, exam):
            return Response(
                {'detail': 'Examen no disponible.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = ExamSubmissionSerializer(
            data=request.data,
            context={'exam': exam},
        )
        serializer.is_valid(raise_exception=True)

        answers = {
            answer['question_id']: answer['option_id']
            for answer in serializer.validated_data['answers']
        }
        exam_score = score_exam(exam, answers)

        with transaction.atomic():
            if isinstance(exam, UnitExam):
                result = UnitExamResult.objects.create(
                    unit_exam=exam,
                    learner=learner,
                    score=exam_score.score,
                    approved=exam_score.approved,
                )
                response_data = UnitExamResultSerializer(result).data
            else:
                level = diagnostic_level_for_score(exam, exam_score.score)
                result = DiagnosticExamResult.objects.create(
                    diagnostic_exam=exam,
                    learner=learner,
                    score=exam_score.score,
                    level_assessed=level,
                )
                learner.level = level
                learner.diagnostic_exam = result
                learner.save(update_fields=['level', 'diagnostic_exam'])
                response_data = DiagnosticExamResultSerializer(result).data

            response_data['correct_count'] = exam_score.correct_count
            response_data['total_questions'] = exam_score.total_questions
            response_data['passing_score'] = exam.passing_score

        return Response(response_data, status=status.HTTP_201_CREATED)


class ExamResultsView(APIView):
    permission_classes = [IsLearner]

    def get(self, request):
        learner = request.user.learner
        unit_results = (
            UnitExamResult.objects.filter(learner=learner)
            .select_related('unit_exam')
            .order_by('-created_at')
        )
        diagnostic_results = (
            DiagnosticExamResult.objects.filter(learner=learner)
            .select_related('diagnostic_exam', 'level_assessed')
            .order_by('-created_at')
        )

        return Response(
            {
                'unit_exam_results': UnitExamResultSerializer(
                    unit_results,
                    many=True,
                ).data,
                'diagnostic_exam_results': DiagnosticExamResultSerializer(
                    diagnostic_results,
                    many=True,
                ).data,
            },
            status=status.HTTP_200_OK,
        )
