from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from .models import (
    Administrator,
    DiagnosticExam,
    DiagnosticExamResult,
    Language,
    Learner,
    Level,
    Option,
    Question,
    Unit,
    UnitExam,
    UnitExamResult,
    User,
)


class ExamApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.admin_user = User.objects.create_user(
            username='exam_admin',
            email='exam.admin@unal.edu.co',
            name='Exam Admin',
            password='StrongPassword123!',
        )
        self.admin = Administrator.objects.create(
            user=self.admin_user,
            department='Lenguas',
            association='UNAL',
        )
        self.language = Language.objects.create(
            name='English',
            code='en',
            created_by=self.admin,
        )
        self.level = Level.objects.create(
            language=self.language,
            code='A1',
            name='Beginner',
            display_order=1,
            created_by_admin=self.admin,
        )
        self.other_level = Level.objects.create(
            language=self.language,
            code='A2',
            name='Elementary',
            display_order=2,
            created_by_admin=self.admin,
        )
        self.advanced_level = Level.objects.create(
            language=self.language,
            code='B2',
            name='Upper Intermediate',
            display_order=4,
            created_by_admin=self.admin,
        )

        self.learner_user = User.objects.create_user(
            username='exam_learner',
            email='exam.learner@unal.edu.co',
            name='Exam Learner',
            password='StrongPassword123!',
        )
        self.learner = Learner.objects.create(
            user=self.learner_user,
            program='Ingeniería de Sistemas',
            level=self.level,
        )

        self.unit = Unit.objects.create(
            level=self.level,
            title='Unit 1',
            order_index=1,
            created_by_admin=self.admin,
        )
        self.other_unit = Unit.objects.create(
            level=self.other_level,
            title='Other Unit',
            order_index=1,
            created_by_admin=self.admin,
        )

        self.unit_exam = UnitExam.objects.create(
            max_score=100,
            passing_score=70,
            created_by=self.admin,
            unit=self.unit,
        )
        self.question_one, self.correct_one, self.wrong_one = self._create_question(
            self.unit_exam,
            order_index=1,
            text='Which word refers to your field of study?',
            correct_text='major',
            wrong_text='campus',
        )
        self.question_two, self.correct_two, self.wrong_two = self._create_question(
            self.unit_exam,
            order_index=2,
            text='Which greeting is appropriate?',
            correct_text='Hello',
            wrong_text='Goodbye',
        )

        self.other_unit_exam = UnitExam.objects.create(
            max_score=100,
            passing_score=70,
            created_by=self.admin,
            unit=self.other_unit,
        )
        self._create_question(
            self.other_unit_exam,
            order_index=1,
            text='Other level question',
            correct_text='yes',
            wrong_text='no',
        )

        self.diagnostic_exam = DiagnosticExam.objects.create(
            max_score=100,
            passing_score=0,
            created_by=self.admin,
            language=self.language,
        )
        self.diagnostic_one, self.diagnostic_correct_one, _ = self._create_question(
            self.diagnostic_exam,
            order_index=1,
            text='Diagnostic question one',
            correct_text='right',
            wrong_text='wrong',
        )
        self.diagnostic_two, self.diagnostic_correct_two, _ = self._create_question(
            self.diagnostic_exam,
            order_index=2,
            text='Diagnostic question two',
            correct_text='right',
            wrong_text='wrong',
        )

        self.client.force_authenticate(self.learner_user)

    def _create_question(
        self,
        exam,
        order_index,
        text,
        correct_text,
        wrong_text,
    ):
        question = Question.objects.create(
            exam=exam,
            question_text=text,
            order_index=order_index,
        )
        correct = Option.objects.create(
            question=question,
            text=correct_text,
            correct=True,
        )
        wrong = Option.objects.create(
            question=question,
            text=wrong_text,
            correct=False,
        )
        return question, correct, wrong

    def test_exam_endpoints_require_learner(self):
        self.client.force_authenticate(None)
        self.assertEqual(
            self.client.get('/api/exams/').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.client.force_authenticate(self.admin_user)
        self.assertEqual(
            self.client.get('/api/exams/').status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_exam_list_includes_level_and_diagnostic_exams(self):
        response = self.client.get('/api/exams/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        by_id = {exam['id']: exam for exam in response.data}
        self.assertEqual(by_id[self.unit_exam.pk]['exam_type'], 'unit')
        self.assertEqual(by_id[self.unit_exam.pk]['question_count'], 2)
        self.assertEqual(
            by_id[self.diagnostic_exam.pk]['exam_type'],
            'diagnostic',
        )
        self.assertNotIn(self.other_unit_exam.pk, by_id)

    def test_exam_detail_hides_correct_answers(self):
        response = self.client.get(f'/api/exams/{self.unit_exam.pk}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['questions']), 2)

        for question in response.data['questions']:
            for option in question['options']:
                self.assertEqual(set(option.keys()), {'id', 'text'})

    def test_exam_detail_rejects_other_level_exam(self):
        response = self.client.get(f'/api/exams/{self.other_unit_exam.pk}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unit_exam_submit_scores_and_creates_result(self):
        response = self.client.post(
            f'/api/exams/{self.unit_exam.pk}/submit/',
            {
                'answers': [
                    {
                        'question_id': self.question_one.pk,
                        'option_id': self.correct_one.pk,
                    },
                    {
                        'question_id': self.question_two.pk,
                        'option_id': self.wrong_two.pk,
                    },
                ],
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['correct_count'], 1)
        self.assertEqual(response.data['total_questions'], 2)
        self.assertEqual(response.data['score'], 50.0)
        self.assertFalse(response.data['approved'])
        self.assertTrue(
            UnitExamResult.objects.filter(
                unit_exam=self.unit_exam,
                learner=self.learner,
            ).exists()
        )

    def test_unit_exam_submit_approves_passing_score(self):
        response = self.client.post(
            f'/api/exams/{self.unit_exam.pk}/submit/',
            {
                'answers': [
                    {
                        'question_id': self.question_one.pk,
                        'option_id': self.correct_one.pk,
                    },
                    {
                        'question_id': self.question_two.pk,
                        'option_id': self.correct_two.pk,
                    },
                ],
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['score'], 100.0)
        self.assertTrue(response.data['approved'])

    def test_submit_rejects_option_from_another_question(self):
        response = self.client.post(
            f'/api/exams/{self.unit_exam.pk}/submit/',
            {
                'answers': [
                    {
                        'question_id': self.question_one.pk,
                        'option_id': self.wrong_two.pk,
                    },
                ],
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_submit_rejects_duplicate_question(self):
        response = self.client.post(
            f'/api/exams/{self.unit_exam.pk}/submit/',
            {
                'answers': [
                    {
                        'question_id': self.question_one.pk,
                        'option_id': self.correct_one.pk,
                    },
                    {
                        'question_id': self.question_one.pk,
                        'option_id': self.wrong_one.pk,
                    },
                ],
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_diagnostic_submit_updates_learner_level(self):
        response = self.client.post(
            f'/api/exams/{self.diagnostic_exam.pk}/submit/',
            {
                'answers': [
                    {
                        'question_id': self.diagnostic_one.pk,
                        'option_id': self.diagnostic_correct_one.pk,
                    },
                    {
                        'question_id': self.diagnostic_two.pk,
                        'option_id': self.diagnostic_correct_two.pk,
                    },
                ],
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['level_assessed']['code'], 'B2')

        self.learner.refresh_from_db()
        self.assertEqual(self.learner.level, self.advanced_level)
        self.assertIsNotNone(self.learner.diagnostic_exam_id)
        self.assertTrue(
            DiagnosticExamResult.objects.filter(
                diagnostic_exam=self.diagnostic_exam,
                learner=self.learner,
            ).exists()
        )

    def test_exam_results_are_scoped_to_learner(self):
        other_user = User.objects.create_user(
            username='other_exam_learner',
            email='other.exam.learner@unal.edu.co',
            name='Other Learner',
            password='StrongPassword123!',
        )
        other_learner = Learner.objects.create(
            user=other_user,
            program='Matemáticas',
            level=self.level,
        )
        UnitExamResult.objects.create(
            unit_exam=self.unit_exam,
            learner=self.learner,
            score=80,
            approved=True,
        )
        UnitExamResult.objects.create(
            unit_exam=self.unit_exam,
            learner=other_learner,
            score=60,
            approved=False,
        )

        response = self.client.get('/api/exams/results/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['unit_exam_results']), 1)
        self.assertEqual(
            response.data['unit_exam_results'][0]['score'],
            80.0,
        )
