from django.test import TestCase
from django.urls import reverse

from .models import (
    Administrator,
    GrammarLesson,
    Language,
    Level,
    RoleplayLesson,
    RoleplayScenario,
    Unit,
    UnitExam,
    User,
    VocabularyLesson,
)


class UnitAdminInlineTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="root",
            email="root@unal.edu.co",
            name="Root",
            password="StrongPass123!",
            is_staff=True,
            is_superuser=True,
        )
        self.admin_profile = Administrator.objects.create(
            user=self.user, department="D", association="A"
        )
        self.lang = Language.objects.create(
            name="English", code="en", created_by=self.admin_profile
        )
        self.level = Level.objects.create(
            language=self.lang,
            code="A1",
            name="A1",
            display_order=1,
            created_by_admin=self.admin_profile,
        )
        self.scenario = RoleplayScenario.objects.create(
            scenario_title="S",
            character_role="C",
            roleplay_context="ctx",
            admin=self.admin_profile,
        )
        self.client.force_login(self.user)
        self.url = reverse("admin:learning_unit_add")

    def _mgmt(self, prefix, total):
        return {
            f"{prefix}-TOTAL_FORMS": total,
            f"{prefix}-INITIAL_FORMS": 0,
            f"{prefix}-MIN_NUM_FORMS": 0,
            f"{prefix}-MAX_NUM_FORMS": 1000,
        }

    def _base(self):
        return {
            "level": self.level.pk,
            "title": "Unit 1",
            "order_index": 1,
            **self._mgmt("lessons", 1),
            "lessons-0-title": "Vocab",
            "lessons-0-order_index": 1,
            "lessons-0-learning_objective": "learn",
            **self._mgmt("lessons-2", 1),
            "lessons-2-0-title": "Grammar",
            "lessons-2-0-order_index": 2,
            "lessons-2-0-learning_objective": "learn",
            **self._mgmt("lessons-3", 1),
            "lessons-3-0-title": "Roleplay",
            "lessons-3-0-order_index": 3,
            "lessons-3-0-learning_objective": "learn",
            "lessons-3-0-roleplay_scenario": self.scenario.pk,
            **self._mgmt("unit_exam", 1),
            "unit_exam-0-max_score": 100,
            "unit_exam-0-passing_score": 70,
            "_save": "Grabar",
        }

    def test_add_unit_with_lessons_and_exam(self):
        response = self.client.post(self.url, self._base(), follow=True)
        self.assertEqual(response.status_code, 200)
        unit = Unit.objects.get(title="Unit 1")
        self.assertEqual(VocabularyLesson.objects.filter(unit=unit).count(), 1)
        self.assertEqual(GrammarLesson.objects.filter(unit=unit).count(), 1)
        self.assertEqual(RoleplayLesson.objects.filter(unit=unit).count(), 1)
        unit_exam = UnitExam.objects.get(unit=unit)
        self.assertEqual(unit_exam.max_score, 100)
        self.assertEqual(unit_exam.passing_score, 70)
        self.assertEqual(unit_exam.created_by, self.admin_profile)
        lesson = VocabularyLesson.objects.get(unit=unit)
        self.assertEqual(lesson.created_by_admin, self.admin_profile)

    def test_duplicate_order_index_is_rejected(self):
        data = self._base()
        data["lessons-2-0-order_index"] = 1
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Unit.objects.filter(title="Unit 1").exists())
        self.assertContains(response, "está repetido")

    def test_unit_exam_admin_creates_exam_and_question(self):
        unit = Unit.objects.create(
            level=self.level,
            title="Unit 2",
            order_index=2,
            created_by_admin=self.admin_profile,
        )
        url = reverse("admin:learning_unitexam_add")
        data = {
            "unit": unit.pk,
            "max_score": 90,
            "passing_score": 60,
            "questions-TOTAL_FORMS": 1,
            "questions-INITIAL_FORMS": 0,
            "questions-MIN_NUM_FORMS": 0,
            "questions-MAX_NUM_FORMS": 1000,
            "questions-0-order_index": 1,
            "questions-0-question_text": "What is the answer?",
            "_save": "Grabar",
        }
        response = self.client.post(url, data, follow=True)
        self.assertEqual(response.status_code, 200)
        unit_exam = UnitExam.objects.get(unit=unit)
        self.assertEqual(unit_exam.created_by, self.admin_profile)
        question = unit_exam.questions.get()
        self.assertEqual(question.question_text, "What is the answer?")
