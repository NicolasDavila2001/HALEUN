import base64
import requests
from unittest.mock import patch

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from .models import (
    Advancement,
    Administrator,
    AITurn,
    ConversationTurn,
    FreeSession,
    GrammarLesson,
    GrammarLessonTopic,
    GrammarTopic,
    InterestCategory,
    InterestCategoryVocabulary,
    Language,
    Learner,
    LearnerTurn,
    Level,
    PracticeSession,
    RoleplayLesson,
    RoleplayScenario,
    Unit,
    User,
    VocabularyLesson,
    VocabularyLessonTopic,
    VocabularyTopic,
)
from .services.prompts import build_lesson_prompt


class ConversationApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.admin_user = User.objects.create_user(
            username='conversation_admin',
            email='conversation.admin@unal.edu.co',
            name='Conversation Admin',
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
        self.other_language = Language.objects.create(
            name='French',
            code='fr',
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

        self.learner_user = User.objects.create_user(
            username='conversation_learner',
            email='conversation.learner@unal.edu.co',
            name='Conversation Learner',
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
            objective='Introduce yourself.',
            created_by_admin=self.admin,
        )
        self.vocabulary_topic = VocabularyTopic.objects.create(
            name='Greetings',
            word='major',
            definition='Field of study',
            example_sentence='My major is Systems Engineering.',
            admin=self.admin,
        )
        self.lesson = VocabularyLesson.objects.create(
            unit=self.unit,
            title='Campus Greetings',
            order_index=1,
            learning_objective='Use greeting vocabulary.',
            created_by_admin=self.admin,
        )
        VocabularyLessonTopic.objects.create(
            vocabulary_topic=self.vocabulary_topic,
            vocabulary_lesson=self.lesson,
        )

        self.second_lesson = VocabularyLesson.objects.create(
            unit=self.unit,
            title='Second Lesson',
            order_index=2,
            learning_objective='Second objective.',
            created_by_admin=self.admin,
        )

        self.other_unit = Unit.objects.create(
            level=self.other_level,
            title='Other Unit',
            order_index=1,
            created_by_admin=self.admin,
        )
        self.other_level_lesson = VocabularyLesson.objects.create(
            unit=self.other_unit,
            title='Other Level Lesson',
            order_index=1,
            learning_objective='Other objective.',
            created_by_admin=self.admin,
        )

        self.category = InterestCategory.objects.create(
            name='University Life',
            description='Campus life and classes.',
            language=self.language,
            created_by_admin=self.admin,
        )
        InterestCategoryVocabulary.objects.create(
            interest_category=self.category,
            vocabulary_topic=self.vocabulary_topic,
            level=self.level,
        )
        self.other_language_category = InterestCategory.objects.create(
            name='Voyages',
            description='Travel topics.',
            language=self.other_language,
            created_by_admin=self.admin,
        )

        self.client.force_authenticate(self.learner_user)

    def test_start_lesson_session(self):
        response = self.client.post(
            '/api/conversation/start/',
            {'mode': 'lesson', 'lesson_id': self.lesson.pk},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['mode'], 'lesson')
        self.assertEqual(response.data['context']['lesson_id'], self.lesson.pk)
        self.assertTrue(
            PracticeSession.objects.filter(
                pk=response.data['session_id'],
                learner=self.learner,
                lesson=self.lesson,
            ).exists()
        )

    def test_start_lesson_session_rejects_locked_or_wrong_level(self):
        locked = self.client.post(
            '/api/conversation/start/',
            {'mode': 'lesson', 'lesson_id': self.second_lesson.pk},
            format='json',
        )
        self.assertEqual(locked.status_code, status.HTTP_403_FORBIDDEN)

        wrong_level = self.client.post(
            '/api/conversation/start/',
            {'mode': 'lesson', 'lesson_id': self.other_level_lesson.pk},
            format='json',
        )
        self.assertEqual(wrong_level.status_code, status.HTTP_403_FORBIDDEN)

    def test_start_free_session(self):
        response = self.client.post(
            '/api/conversation/start/',
            {'mode': 'free', 'interest_category_id': self.category.pk},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['mode'], 'free')
        self.assertEqual(
            response.data['context']['interest_category']['id'],
            self.category.pk,
        )
        self.assertEqual(
            response.data['context']['target_vocabulary'][0]['word'],
            'major',
        )
        self.assertTrue(
            FreeSession.objects.filter(
                pk=response.data['session_id'],
                learner=self.learner,
                interest_category=self.category,
            ).exists()
        )

    def test_start_free_session_rejects_other_language(self):
        response = self.client.post(
            '/api/conversation/start/',
            {
                'mode': 'free',
                'interest_category_id': self.other_language_category.pk,
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_start_rejects_invalid_payloads(self):
        missing_lesson = self.client.post(
            '/api/conversation/start/',
            {'mode': 'lesson'},
            format='json',
        )
        self.assertEqual(missing_lesson.status_code, status.HTTP_400_BAD_REQUEST)

        missing_category = self.client.post(
            '/api/conversation/start/',
            {'mode': 'free'},
            format='json',
        )
        self.assertEqual(
            missing_category.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        invalid_mode = self.client.post(
            '/api/conversation/start/',
            {'mode': 'other'},
            format='json',
        )
        self.assertEqual(invalid_mode.status_code, status.HTTP_400_BAD_REQUEST)

    def test_start_requires_learner_with_level(self):
        learner_user = User.objects.create_user(
            username='no_level_learner',
            email='no.level.learner@unal.edu.co',
            name='No Level Learner',
            password='StrongPassword123!',
        )
        Learner.objects.create(
            user=learner_user,
            program='Matemáticas',
            level=None,
        )
        self.client.force_authenticate(learner_user)

        response = self.client.post(
            '/api/conversation/start/',
            {'mode': 'lesson', 'lesson_id': self.lesson.pk},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def _create_practice_session(self):
        return PracticeSession.objects.create(
            learner=self.learner,
            lesson=self.lesson,
        )

    def _audio(self):
        return SimpleUploadedFile(
            'learner.webm',
            b'audio-bytes',
            content_type='audio/webm',
        )

    def test_turn_persists_turn_and_uses_lesson_prompt(self):
        session = self._create_practice_session()

        with patch(
            'learning.views_conversation.ConversationService'
        ) as service_class:
            service_class.return_value.process_turn.return_value = {
                'learner_text': 'Hello teacher',
                'tutor_text': 'Hola, very good.',
                'tutor_audio': b'audio-response',
            }

            response = self.client.post(
                '/api/conversation/turn/',
                {
                    'session_id': session.pk,
                    'audio': self._audio(),
                    'language': 'en',
                },
                format='multipart',
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['session_id'], session.pk)
        self.assertEqual(response.data['learner_text'], 'Hello teacher')
        self.assertEqual(response.data['tutor_text'], 'Hola, very good.')
        self.assertEqual(
            response.data['tutor_audio'],
            base64.b64encode(b'audio-response').decode('ascii'),
        )
        self.assertTrue(
            ConversationTurn.objects.filter(session=session).exists()
        )
        self.assertTrue(
            LearnerTurn.objects.filter(
                transcription='Hello teacher'
            ).exists()
        )
        self.assertTrue(
            AITurn.objects.filter(
                generated_text='Hola, very good.'
            ).exists()
        )

        call_kwargs = service_class.return_value.process_turn.call_args.kwargs
        self.assertIn('Campus Greetings', call_kwargs['system_instruction'])
        self.assertIn('Use greeting vocabulary.', call_kwargs['system_instruction'])
        self.assertIn('major', call_kwargs['system_instruction'])
        self.assertEqual(call_kwargs['history'], [])

    def test_turn_uses_persisted_history(self):
        session = self._create_practice_session()
        learner_turn = LearnerTurn.objects.create(transcription='Previous learner')
        ai_turn = AITurn.objects.create(generated_text='Previous tutor')
        ConversationTurn.objects.create(
            session=session,
            learner_turn=learner_turn,
            ai_turn=ai_turn,
        )

        with patch(
            'learning.views_conversation.ConversationService'
        ) as service_class:
            service_class.return_value.process_turn.return_value = {
                'learner_text': 'New learner',
                'tutor_text': 'New tutor',
                'tutor_audio': b'audio',
            }

            response = self.client.post(
                '/api/conversation/turn/',
                {
                    'session_id': session.pk,
                    'audio': self._audio(),
                    'language': 'en',
                },
                format='multipart',
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        history = service_class.return_value.process_turn.call_args.kwargs['history']
        self.assertEqual(
            history,
            [
                {'role': 'user', 'content': 'Previous learner'},
                {'role': 'assistant', 'content': 'Previous tutor'},
            ],
        )

    def test_turn_returns_bad_request_for_empty_speech(self):
        session = self._create_practice_session()

        with patch(
            'learning.views_conversation.ConversationService'
        ) as service_class:
            service_class.return_value.process_turn.side_effect = ValueError(
                'No speech detected'
            )
            response = self.client.post(
                '/api/conversation/turn/',
                {
                    'session_id': session.pk,
                    'audio': self._audio(),
                },
                format='multipart',
            )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            response.data['detail'],
            'No speech detected',
        )

    def test_turn_returns_gateway_timeout_when_inference_times_out(self):
        session = self._create_practice_session()

        with patch(
            'learning.views_conversation.ConversationService'
        ) as service_class:
            service_class.return_value.process_turn.side_effect = (
                requests.exceptions.Timeout()
            )
            response = self.client.post(
                '/api/conversation/turn/',
                {
                    'session_id': session.pk,
                    'audio': self._audio(),
                },
                format='multipart',
            )

        self.assertEqual(response.status_code, status.HTTP_504_GATEWAY_TIMEOUT)

    def test_turn_returns_bad_gateway_when_inference_service_fails(self):
        session = self._create_practice_session()

        with patch(
            'learning.views_conversation.ConversationService'
        ) as service_class:
            service_class.return_value.process_turn.side_effect = RuntimeError(
                'provider unavailable'
            )
            response = self.client.post(
                '/api/conversation/turn/',
                {
                    'session_id': session.pk,
                    'audio': self._audio(),
                },
                format='multipart',
            )

        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)

    def test_turn_rejects_foreign_or_finished_session(self):
        other_user = User.objects.create_user(
            username='foreign_session_learner',
            email='foreign.session.learner@unal.edu.co',
            name='Foreign Learner',
            password='StrongPassword123!',
        )
        other_learner = Learner.objects.create(
            user=other_user,
            program='Física',
            level=self.level,
        )
        foreign_session = PracticeSession.objects.create(
            learner=other_learner,
            lesson=self.lesson,
        )

        foreign_response = self.client.post(
            '/api/conversation/turn/',
            {
                'session_id': foreign_session.pk,
                'audio': self._audio(),
                'language': 'en',
            },
            format='multipart',
        )
        self.assertEqual(
            foreign_response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        session = self._create_practice_session()
        session.finished = True
        session.save(update_fields=['finished'])

        finished_response = self.client.post(
            '/api/conversation/turn/',
            {
                'session_id': session.pk,
                'audio': self._audio(),
                'language': 'en',
            },
            format='multipart',
        )
        self.assertEqual(
            finished_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_finish_lesson_session_completes_lesson(self):
        session = self._create_practice_session()

        with patch(
            'learning.services.conversation_sessions.evaluate_lesson_session',
            return_value={'score': 85, 'feedback': 'Buen trabajo.'},
        ):
            response = self.client.post(
                f'/api/conversation/{session.pk}/finish/',
                {},
                format='json',
            )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['finished'])
        self.assertTrue(response.data['lesson_completed'])
        self.assertIsNotNone(response.data['advancement_id'])
        self.assertEqual(
            response.data['evaluation_score'],
            85,
        )
        self.assertEqual(response.data['feedback'], 'Buen trabajo.')

        session.refresh_from_db()
        self.assertTrue(session.finished)
        self.assertIsNotNone(session.completed_at)
        self.assertTrue(
            Advancement.objects.filter(
                learner=self.learner,
                lesson=self.lesson,
            ).exists()
        )

    def test_finish_lesson_session_is_idempotent(self):
        session = self._create_practice_session()

        with patch(
            'learning.services.conversation_sessions.evaluate_lesson_session',
            return_value={'score': 85, 'feedback': 'Buen trabajo.'},
        ):
            first = self.client.post(
                f'/api/conversation/{session.pk}/finish/',
                {},
                format='json',
            )
            second = self.client.post(
                f'/api/conversation/{session.pk}/finish/',
                {},
                format='json',
            )

        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(
            Advancement.objects.filter(
                learner=self.learner,
                lesson=self.lesson,
            ).count(),
            1,
        )

    def test_finish_free_session_does_not_create_advancement(self):
        session = FreeSession.objects.create(
            learner=self.learner,
            interest_category=self.category,
        )

        response = self.client.post(
            f'/api/conversation/{session.pk}/finish/',
            {},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['finished'])
        self.assertFalse(response.data['lesson_completed'])
        self.assertFalse(
            Advancement.objects.filter(
                learner=self.learner,
                lesson=self.lesson,
            ).exists()
        )

    def test_finish_rejects_foreign_session(self):
        other_user = User.objects.create_user(
            username='finish_foreign_learner',
            email='finish.foreign.learner@unal.edu.co',
            name='Finish Foreign Learner',
            password='StrongPassword123!',
        )
        other_learner = Learner.objects.create(
            user=other_user,
            program='Química',
            level=self.level,
        )
        session = PracticeSession.objects.create(
            learner=other_learner,
            lesson=self.lesson,
        )

        response = self.client.post(
            f'/api/conversation/{session.pk}/finish/',
            {},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_interest_category_list_is_scoped_to_learner_language(self):
        response = self.client.get('/api/interest-categories/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        by_id = {category['id']: category for category in response.data}
        self.assertIn(self.category.pk, by_id)
        self.assertNotIn(self.other_language_category.pk, by_id)
        self.assertEqual(
            by_id[self.category.pk]['target_vocabulary'][0]['word'],
            'major',
        )


class ConversationPromptTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(
            username='prompt_admin',
            email='prompt.admin@unal.edu.co',
            name='Prompt Admin',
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
        self.learner_user = User.objects.create_user(
            username='prompt_learner',
            email='prompt.learner@unal.edu.co',
            name='Prompt Learner',
            password='StrongPassword123!',
        )
        self.learner = Learner.objects.create(
            user=self.learner_user,
            program='Ingeniería',
            level=self.level,
        )
        self.unit = Unit.objects.create(
            level=self.level,
            title='Unit 1',
            order_index=1,
            created_by_admin=self.admin,
        )

    def test_grammar_prompt_includes_rule(self):
        topic = GrammarTopic.objects.create(
            name='Verb To Be',
            rule_name='Present Simple of To Be',
            structure_formula='Subject + am/is/are + complement',
            admin=self.admin,
        )
        lesson = GrammarLesson.objects.create(
            unit=self.unit,
            title='Verb To Be',
            order_index=1,
            learning_objective='Use the verb to be.',
            created_by_admin=self.admin,
        )
        GrammarLessonTopic.objects.create(
            grammar_topic=topic,
            grammar_lesson=lesson,
        )
        session = PracticeSession.objects.create(
            learner=self.learner,
            lesson=lesson,
        )

        prompt = build_lesson_prompt(session)
        self.assertIn('Present Simple of To Be', prompt)
        self.assertIn('Subject + am/is/are + complement', prompt)

    def test_roleplay_prompt_includes_scenario(self):
        scenario = RoleplayScenario.objects.create(
            scenario_title='First Day',
            character_role='Peer Mentor',
            roleplay_context='Welcome a new student.',
            admin=self.admin,
        )
        lesson = RoleplayLesson.objects.create(
            unit=self.unit,
            title='Roleplay: Meeting a Classmate',
            order_index=1,
            learning_objective='Introduce yourself.',
            created_by_admin=self.admin,
            roleplay_scenario=scenario,
        )
        session = PracticeSession.objects.create(
            learner=self.learner,
            lesson=lesson,
        )

        prompt = build_lesson_prompt(session)
        self.assertIn('First Day', prompt)
        self.assertIn('Peer Mentor', prompt)
        self.assertIn('Welcome a new student.', prompt)
