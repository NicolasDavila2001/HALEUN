from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from .models import (
    AdminAuditLog,
    Administrator,
    Advancement,
    AIConnection,
    AIProvider,
    ConversationTurn,
    FreeSession,
    GrammarLesson,
    InterestCategory,
    InterestCategoryVocabulary,
    Lesson,
    Language,
    Learner,
    LearnerTurn,
    Level,
    ModerationReport,
    Option,
    PracticeSession,
    RoleplayLesson,
    RoleplayScenario,
    Unit,
    UnitExam,
    UnitExamResult,
    User,
    VocabularyLesson,
    VocabularyTopic,
)


class HaleunSchemaAndSeedTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(
            username="admin_test",
            email="admin.test@unal.edu.co",
            name="Admin Test",
            password="StrongPassword123!",
            is_staff=True,
        )
        self.admin_profile = Administrator.objects.create(
            user=self.admin_user,
            department="Lenguas",
            association="UNAL",
        )
        self.learner_user = User.objects.create_user(
            username="learner_test",
            email="learner.test@unal.edu.co",
            name="Learner Test",
            password="StrongPassword123!",
        )
        self.english = Language.objects.create(
            name="English",
            code="en",
            created_by=self.admin_profile,
        )
        self.level_a1 = Level.objects.create(
            language=self.english,
            code="A1",
            name="Beginner",
            display_order=1,
            created_by_admin=self.admin_profile,
        )
        self.level_a2 = Level.objects.create(
            language=self.english,
            code="A2",
            name="Elementary",
            display_order=2,
            created_by_admin=self.admin_profile,
        )
        self.learner = Learner.objects.create(
            user=self.learner_user,
            program="Ingeniería de Sistemas",
            level=self.level_a1,
        )

    def test_institutional_email_validation(self):
        valid_user = User(
            username="student_unal",
            email="student@unal.edu.co",
            name="Student UNAL",
        )
        valid_user.set_password("StrongPassword123!")
        valid_user.full_clean(exclude=["password"])

        invalid_user = User(
            username="external_user",
            email="external@gmail.com",
            name="External User",
        )
        invalid_user.set_password("StrongPassword123!")
        with self.assertRaises(ValidationError):
            invalid_user.full_clean()

    def test_create_user_rejects_external_email(self):
        """FR02/NFR06: the ORM must not bypass the institutional-email rule."""
        with self.assertRaises(ValidationError):
            User.objects.create_user(
                username="external_orm",
                email="someone@gmail.com",
                name="External ORM",
                password="StrongPassword123!",
            )
        self.assertFalse(User.objects.filter(username="external_orm").exists())

    def test_save_rejects_lookalike_and_malformed_emails(self):
        invalid_emails = [
            "x@evil.com@unal.edu.co",  # ends with the suffix but is not institutional
            "a@unal.edu.co.evil.com",  # institutional domain used as a prefix
            "a@mail.unal.edu.co",  # subdomain is not the institutional domain
            "@unal.edu.co",  # empty local part
            "a b@unal.edu.co",  # whitespace in local part
            "a@@unal.edu.co",  # repeated @
            "unal.edu.co",  # no @ at all
            "",  # empty
        ]
        for email in invalid_emails:
            with self.subTest(email=email):
                with self.assertRaises(ValidationError):
                    User(username="lookalike", email=email, name="Lookalike").save()
        self.assertFalse(User.objects.filter(username="lookalike").exists())

    def test_save_normalizes_valid_institutional_email(self):
        user = User.objects.create_user(
            username="mixed_case",
            email="  Nuevo.Usuario@UNAL.EDU.CO ",
            name="Mixed Case",
            password="StrongPassword123!",
        )
        user.refresh_from_db()
        self.assertEqual(user.email, "nuevo.usuario@unal.edu.co")

    def test_changing_email_to_external_domain_is_rejected(self):
        original = self.learner_user.email
        self.learner_user.email = "learner.test@gmail.com"
        with self.assertRaises(ValidationError):
            self.learner_user.save()
        self.learner_user.refresh_from_db()
        self.assertEqual(self.learner_user.email, original)

    def test_partial_save_without_email_does_not_lock_out_legacy_accounts(self):
        """Django login does save(update_fields=['last_login']); it must keep working
        for pre-existing accounts even if their stored email predates the rule."""
        # bulk_create bypasses save(), simulating a row created before the rule existed.
        User.objects.bulk_create(
            [User(username="legacy", email="legacy@gmail.com", name="Legacy")]
        )
        legacy = User.objects.get(username="legacy")
        legacy.last_login = timezone.now()
        legacy.save(update_fields=["last_login"])  # must not raise
        with self.assertRaises(ValidationError):
            legacy.save()  # a full save re-validates the email

    def test_profile_roles(self):
        self.assertTrue(self.admin_user.is_administrator)
        self.assertFalse(self.admin_user.is_learner)
        self.assertTrue(self.learner_user.is_learner)
        self.assertFalse(self.learner_user.is_administrator)

    def test_composite_unique_constraints_allow_reuse_across_parents(self):
        french = Language.objects.create(
            name="French", code="fr", created_by=self.admin_profile
        )
        fr_a1 = Level.objects.create(
            language=french,
            code="A1",
            name="Débutant",
            display_order=1,
            created_by_admin=self.admin_profile,
        )
        self.assertEqual(fr_a1.code, "A1")

        u1_a1 = Unit.objects.create(
            level=self.level_a1,
            title="Unit 1",
            order_index=1,
            created_by_admin=self.admin_profile,
        )
        u1_a2 = Unit.objects.create(
            level=self.level_a2,
            title="Unit 1",
            order_index=1,
            created_by_admin=self.admin_profile,
        )
        self.assertNotEqual(u1_a1.pk, u1_a2.pk)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Unit.objects.create(
                    level=self.level_a1,
                    title="Duplicate Unit Order",
                    order_index=1,
                    created_by_admin=self.admin_profile,
                )

    def test_lesson_subtypes_and_hybrid_advancement(self):
        unit = Unit.objects.create(
            level=self.level_a1,
            title="Unit 1",
            order_index=1,
            created_by_admin=self.admin_profile,
        )
        vocab_lesson = VocabularyLesson.objects.create(
            unit=unit,
            title="Vocab 1",
            order_index=1,
            learning_objective="Learn greetings",
            created_by_admin=self.admin_profile,
        )
        grammar_lesson = GrammarLesson.objects.create(
            unit=unit,
            title="Grammar 1",
            order_index=2,
            learning_objective="Learn verb to be",
            created_by_admin=self.admin_profile,
        )
        scenario = RoleplayScenario.objects.create(
            scenario_title="Cafe Order",
            character_role="Barista",
            roleplay_context="Ordering coffee on campus.",
            admin=self.admin_profile,
        )
        roleplay_lesson = RoleplayLesson.objects.create(
            unit=unit,
            title="Roleplay 1",
            order_index=3,
            learning_objective="Order coffee politely",
            created_by_admin=self.admin_profile,
            roleplay_scenario=scenario,
        )

        self.assertEqual(vocab_lesson.lesson_ptr.lesson_type, "vocabulary")
        self.assertEqual(grammar_lesson.lesson_ptr.lesson_type, "grammar")
        self.assertEqual(roleplay_lesson.lesson_ptr.lesson_type, "roleplay")

        unit_exam = UnitExam.objects.create(
            max_score=100,
            passing_score=70,
            created_by=self.admin_profile,
            unit=unit,
        )
        exam_result = UnitExamResult.objects.create(
            unit_exam=unit_exam,
            learner=self.learner,
            score=85.0,
            approved=True,
            feedback="Great vocabulary usage.",
        )
        self.assertEqual(exam_result.unit_exam, unit_exam)
        vocab_adv = Advancement.objects.create(
            learner=self.learner,
            lesson=vocab_lesson,
            evaluation_score=85.0,
        )
        roleplay_adv = Advancement.objects.create(
            learner=self.learner,
            lesson=roleplay_lesson,
            evaluation_score=90.0,
            feedback="Natural conversation flow.",
        )
        self.assertEqual(vocab_adv.evaluation_score, 85.0)
        self.assertEqual(roleplay_adv.evaluation_score, 90.0)

    def test_interest_category_vocabulary_filtering_and_sessions(self):
        category = InterestCategory.objects.create(
            name="Engineering",
            description="Engineering topics",
            language=self.english,
            created_by_admin=self.admin_profile,
        )
        v_a1 = VocabularyTopic.objects.create(
            name="Basics",
            word="algorithm",
            definition="Step-by-step procedure",
            example_sentence="We write an algorithm.",
            admin=self.admin_profile,
        )
        v_a2 = VocabularyTopic.objects.create(
            name="Intermediate",
            word="architecture",
            definition="System structure",
            example_sentence="Clean architecture helps maintainability.",
            admin=self.admin_profile,
        )
        InterestCategoryVocabulary.objects.create(
            interest_category=category,
            vocabulary_topic=v_a1,
            level=self.level_a1,
        )
        InterestCategoryVocabulary.objects.create(
            interest_category=category,
            vocabulary_topic=v_a2,
            level=self.level_a2,
        )

        a1_words = list(
            InterestCategoryVocabulary.objects.filter(
                interest_category=category,
                level=self.learner.level,
            ).values_list("vocabulary_topic__word", flat=True)
        )
        self.assertEqual(a1_words, ["algorithm"])

        free_session = FreeSession.objects.create(
            learner=self.learner,
            interest_category=category,
        )
        learner_turn = LearnerTurn.objects.create(
            transcription="Hello, I want to talk about algorithms."
        )
        turn = ConversationTurn.objects.create(
            session=free_session,
            learner_turn=learner_turn,
            ai_turn=None,
        )
        self.assertIsNone(turn.ai_turn)

        unit = Unit.objects.create(
            level=self.level_a1,
            title="Unit 1",
            order_index=1,
            created_by_admin=self.admin_profile,
        )
        lesson = VocabularyLesson.objects.create(
            unit=unit,
            title="Vocab",
            order_index=1,
            learning_objective="Practice",
            created_by_admin=self.admin_profile,
        )
        practice = PracticeSession.objects.create(learner=self.learner, lesson=lesson)
        self.assertEqual(practice.lesson, lesson)

    def test_moderation_report_and_audit_rollback_window(self):
        category = InterestCategory.objects.create(
            name="General",
            language=self.english,
            created_by_admin=self.admin_profile,
        )
        session = FreeSession.objects.create(
            learner=self.learner, interest_category=category
        )
        report = ModerationReport.objects.create(
            session=session,
            learner=self.learner,
            reason="Inappropriate language",
        )
        self.assertFalse(report.resolved)

        recent_log = AdminAuditLog.objects.create(
            admin=self.admin_profile,
            action=AdminAuditLog.Action.UPDATE,
            model_name="Level",
            object_id=str(self.level_a1.pk),
            previous_state={"name": "Old"},
            new_state={"name": "Beginner"},
        )
        self.assertTrue(recent_log.can_rollback)

        old_log = AdminAuditLog.objects.create(
            admin=self.admin_profile,
            action=AdminAuditLog.Action.UPDATE,
            model_name="Level",
            object_id=str(self.level_a1.pk),
            previous_state={"name": "Old"},
            new_state={"name": "Beginner"},
        )
        AdminAuditLog.objects.filter(pk=old_log.pk).update(
            created_at=timezone.now() - timedelta(hours=25),
        )
        old_log.refresh_from_db()
        self.assertFalse(old_log.can_rollback)

    def test_ai_connection_hybrid_defaults(self):
        provider, _ = AIProvider.objects.get_or_create(
            name="Google Gemini",
            slug="google-gemini",
        )
        conn = AIConnection.objects.create(provider=provider, learner=self.learner)
        self.assertEqual(conn.available_tokens, 50000)
        self.assertFalse(conn.has_custom_api_key)

    def test_seed_haleun_is_idempotent(self):
        call_command("seed_haleun")
        call_command("seed_haleun")
        self.assertEqual(Level.objects.filter(language__code="en").count(), 4)
        self.assertEqual(InterestCategory.objects.count(), 3)
        self.assertEqual(Unit.objects.count(), 12)
        self.assertEqual(Lesson.objects.count(), 36)
        self.assertEqual(UnitExam.objects.count(), 12)
        self.assertEqual(Option.objects.count(), 52)
        self.assertEqual(Option.objects.filter(correct=True).count(), 13)
        self.assertTrue(
            AIProvider.objects.filter(slug="google-gemini", is_active=True).exists()
        )

    def test_health_endpoint(self):
        client = APIClient()
        response = client.get("/api/health/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "ok")


class Fase1AuthAndOnboardingTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        call_command("seed_haleun")

    def test_register_rejects_invalid_emails_mismatched_passwords_and_duplicates(self):
        bad_domain = self.client.post(
            "/api/auth/register/",
            {
                "name": "Usuario Externo",
                "email": "externo@gmail.com",
                "program": "Ingeniería",
                "password": "StrongPassword123!",
                "password_confirm": "StrongPassword123!",
            },
            format="json",
        )
        self.assertEqual(bad_domain.status_code, status.HTTP_400_BAD_REQUEST)

        mismatch = self.client.post(
            "/api/auth/register/",
            {
                "name": "Estudiante UNAL",
                "email": "nuevo@unal.edu.co",
                "program": "Ingeniería",
                "password": "StrongPassword123!",
                "password_confirm": "DifferentPassword123!",
            },
            format="json",
        )
        self.assertEqual(mismatch.status_code, status.HTTP_400_BAD_REQUEST)

        duplicate = self.client.post(
            "/api/auth/register/",
            {
                "name": "Duplicado",
                "email": "ADMIN.HALEUN@unal.edu.co",
                "program": "Ingeniería",
                "password": "StrongPassword123!",
                "password_confirm": "StrongPassword123!",
            },
            format="json",
        )
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_creates_learner_connection_and_issues_jwt(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "name": "Sara Sepúlveda",
                "email": "  ssepulveda@UNAL.EDU.CO ",
                "program": "Ingeniería de Sistemas",
                "password": "StrongPassword123!",
                "password_confirm": "StrongPassword123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        user_data = response.data["user"]
        self.assertEqual(user_data["email"], "ssepulveda@unal.edu.co")
        self.assertEqual(user_data["role"], "learner")
        self.assertTrue(user_data["needs_onboarding"])
        self.assertEqual(user_data["learner"]["available_tokens"], 50000)
        self.assertEqual(
            user_data["learner"]["selected_provider"]["slug"], "google-gemini"
        )

    def test_login_normalizes_email_and_blocks_restricted_users(self):
        self.client.post(
            "/api/auth/register/",
            {
                "name": "Estudiante Login",
                "email": "login.test@unal.edu.co",
                "program": "Matemáticas",
                "password": "StrongPassword123!",
            },
            format="json",
        )
        ok_res = self.client.post(
            "/api/auth/token/",
            {"email": "LOGIN.TEST@UNAL.EDU.CO", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(ok_res.status_code, status.HTTP_200_OK)
        self.assertEqual(ok_res.data["user"]["email"], "login.test@unal.edu.co")

        User.objects.filter(email="login.test@unal.edu.co").update(is_restricted=True)
        blocked_res = self.client.post(
            "/api/auth/token/",
            {"email": "login.test@unal.edu.co", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(blocked_res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_endpoint_auth_patch_and_restricted_block(self):
        unauth = self.client.get("/api/auth/me/")
        self.assertEqual(unauth.status_code, status.HTTP_401_UNAUTHORIZED)

        reg = self.client.post(
            "/api/auth/register/",
            {
                "name": "Perfil Inicial",
                "email": "perfil@unal.edu.co",
                "program": "Física",
                "password": "StrongPassword123!",
            },
            format="json",
        )
        access = reg.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

        get_res = self.client.get("/api/auth/me/")
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        self.assertEqual(get_res.data["learner"]["program"], "Física")

        patch_res = self.client.patch(
            "/api/auth/me/",
            {"name": "Perfil Actualizado", "program": "Ingeniería Eléctrica"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["name"], "Perfil Actualizado")
        self.assertEqual(patch_res.data["learner"]["program"], "Ingeniería Eléctrica")

        User.objects.filter(email="perfil@unal.edu.co").update(is_restricted=True)
        restricted_res = self.client.get("/api/auth/me/")
        self.assertEqual(restricted_res.status_code, status.HTTP_403_FORBIDDEN)

    def test_logout_blacklists_refresh_token(self):
        reg = self.client.post(
            "/api/auth/register/",
            {
                "name": "Logout Test",
                "email": "logout@unal.edu.co",
                "program": "Biología",
                "password": "StrongPassword123!",
            },
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {reg.data['access']}")
        logout_res = self.client.post(
            "/api/auth/logout/",
            {"refresh": reg.data["refresh"]},
            format="json",
        )
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)

        refresh_res = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": reg.data["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_onboarding_start_lowest_assigns_a1_and_blocks_admin(self):
        reg = self.client.post(
            "/api/auth/register/",
            {
                "name": "Onboarding Student",
                "email": "onboard@unal.edu.co",
                "program": "Química",
                "password": "StrongPassword123!",
            },
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {reg.data['access']}")
        onboard_res = self.client.post(
            "/api/onboarding/start-lowest/", {}, format="json"
        )
        self.assertEqual(onboard_res.status_code, status.HTTP_200_OK)
        self.assertFalse(onboard_res.data["needs_onboarding"])
        self.assertEqual(onboard_res.data["learner"]["level"]["code"], "A1")

        admin_login = self.client.post(
            "/api/auth/token/",
            {"email": "admin.haleun@unal.edu.co", "password": "AdminHaleun2026!"},
            format="json",
        )
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {admin_login.data['access']}"
        )
        admin_onboard = self.client.post(
            "/api/onboarding/start-lowest/", {}, format="json"
        )
        self.assertEqual(admin_onboard.status_code, status.HTTP_403_FORBIDDEN)
