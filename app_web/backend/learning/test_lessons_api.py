from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from .models import (
    Advancement,
    Administrator,
    GrammarLesson,
    GrammarLessonTopic,
    GrammarTopic,
    Language,
    Learner,
    Level,
    RoleplayLesson,
    RoleplayLessonTopic,
    RoleplayScenario,
    Topic,
    Unit,
    User,
    VocabularyLesson,
    VocabularyLessonTopic,
    VocabularyTopic,
)


class LessonApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.admin_user = User.objects.create_user(
            username='lesson_admin',
            email='lesson.admin@unal.edu.co',
            name='Lesson Admin',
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

        self.learner_user = User.objects.create_user(
            username='lesson_learner',
            email='lesson.learner@unal.edu.co',
            name='Lesson Learner',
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
        self.second_unit = Unit.objects.create(
            level=self.level,
            title='Unit 2',
            order_index=2,
            created_by_admin=self.admin,
        )
        self.other_unit = Unit.objects.create(
            level=self.other_level,
            title='Other Unit',
            order_index=1,
            created_by_admin=self.admin,
        )

        self.vocabulary_topic = VocabularyTopic.objects.create(
            name='Greetings',
            word='major',
            definition='Field of study',
            example_sentence='My major is Systems Engineering.',
            admin=self.admin,
        )
        self.vocabulary_lesson = VocabularyLesson.objects.create(
            unit=self.unit,
            title='Campus Greetings',
            order_index=1,
            learning_objective='Use greeting vocabulary.',
            created_by_admin=self.admin,
        )
        VocabularyLessonTopic.objects.create(
            vocabulary_topic=self.vocabulary_topic,
            vocabulary_lesson=self.vocabulary_lesson,
        )

        self.grammar_topic = GrammarTopic.objects.create(
            name='Verb To Be',
            rule_name='Present Simple of To Be',
            structure_formula='Subject + am/is/are + complement',
            admin=self.admin,
        )
        self.grammar_lesson = GrammarLesson.objects.create(
            unit=self.unit,
            title='Verb To Be',
            order_index=2,
            learning_objective='Use the verb to be.',
            created_by_admin=self.admin,
        )
        GrammarLessonTopic.objects.create(
            grammar_topic=self.grammar_topic,
            grammar_lesson=self.grammar_lesson,
        )

        self.scenario = RoleplayScenario.objects.create(
            scenario_title='First Day',
            character_role='Peer Mentor',
            roleplay_context='Welcome a new student.',
            admin=self.admin,
        )
        self.roleplay_lesson = RoleplayLesson.objects.create(
            unit=self.unit,
            title='Roleplay: Meeting a Classmate',
            order_index=3,
            learning_objective='Introduce yourself.',
            created_by_admin=self.admin,
            roleplay_scenario=self.scenario,
        )
        self.topic = Topic.objects.create(name='Introduction', admin=self.admin)
        RoleplayLessonTopic.objects.create(
            topic=self.topic,
            roleplay_lesson=self.roleplay_lesson,
        )

        self.second_unit_lesson = VocabularyLesson.objects.create(
            unit=self.second_unit,
            title='Second Unit Vocabulary',
            order_index=1,
            learning_objective='Second unit objective.',
            created_by_admin=self.admin,
        )

        self.other_level_lesson = VocabularyLesson.objects.create(
            unit=self.other_unit,
            title='Other Level Lesson',
            order_index=1,
            learning_objective='Other level objective.',
            created_by_admin=self.admin,
        )

        self.client.force_authenticate(self.learner_user)

    def test_lesson_list_requires_learner(self):
        self.client.force_authenticate(None)
        unauth = self.client.get('/api/lessons/')
        self.assertEqual(unauth.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(self.admin_user)
        admin = self.client.get('/api/lessons/')
        self.assertEqual(admin.status_code, status.HTTP_403_FORBIDDEN)

    def test_lesson_list_marks_first_available_and_rest_locked(self):
        response = self.client.get('/api/lessons/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        by_id = {lesson['id']: lesson for lesson in response.data}
        self.assertEqual(by_id[self.vocabulary_lesson.pk]['status'], 'available')
        self.assertEqual(by_id[self.grammar_lesson.pk]['status'], 'locked')
        self.assertEqual(by_id[self.roleplay_lesson.pk]['status'], 'locked')
        self.assertEqual(by_id[self.second_unit_lesson.pk]['status'], 'locked')
        self.assertNotIn(self.other_level_lesson.pk, by_id)

    def test_lesson_list_filters_by_type_and_unit(self):
        response = self.client.get('/api/lessons/', {'type': 'grammar'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([lesson['id'] for lesson in response.data], [self.grammar_lesson.pk])

        response = self.client.get('/api/lessons/', {'unit': self.second_unit.pk})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([lesson['id'] for lesson in response.data], [self.second_unit_lesson.pk])

    def test_lesson_list_rejects_invalid_filters(self):
        self.assertEqual(
            self.client.get('/api/lessons/', {'type': 'unknown'}).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.get('/api/lessons/', {'status': 'unknown'}).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.get('/api/lessons/', {'unit': 'abc'}).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_locked_lesson_detail_returns_forbidden(self):
        response = self.client.get(f'/api/lessons/{self.grammar_lesson.pk}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_lesson_detail_returns_vocabulary_content(self):
        response = self.client.get(f'/api/lessons/{self.vocabulary_lesson.pk}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['lesson_type'], 'vocabulary')
        self.assertEqual(
            response.data['content']['topics'][0]['word'],
            'major',
        )

    def test_lesson_detail_returns_grammar_and_roleplay_content(self):
        Advancement.objects.create(
            learner=self.learner,
            lesson=self.vocabulary_lesson,
            evaluation_score=80,
        )
        grammar_response = self.client.get(f'/api/lessons/{self.grammar_lesson.pk}/')
        self.assertEqual(grammar_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            grammar_response.data['content']['topics'][0]['rule_name'],
            'Present Simple of To Be',
        )

        Advancement.objects.create(
            learner=self.learner,
            lesson=self.grammar_lesson,
            evaluation_score=80,
        )
        roleplay_response = self.client.get(f'/api/lessons/{self.roleplay_lesson.pk}/')
        self.assertEqual(roleplay_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            roleplay_response.data['content']['scenario']['scenario_title'],
            'First Day',
        )
        self.assertEqual(
            roleplay_response.data['content']['topics'][0]['name'],
            'Introduction',
        )

    def test_lesson_detail_returns_not_found_for_other_level(self):
        response = self.client.get(f'/api/lessons/{self.other_level_lesson.pk}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_complete_lesson_unlocks_next_lesson(self):
        response = self.client.post(
            f'/api/lessons/{self.vocabulary_lesson.pk}/complete/',
            {'evaluation_score': 80, 'feedback': 'Good work'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(
            Advancement.objects.filter(
                learner=self.learner,
                lesson=self.vocabulary_lesson,
            ).exists()
        )

        next_lesson = self.client.get(f'/api/lessons/{self.grammar_lesson.pk}/')
        self.assertEqual(next_lesson.status_code, status.HTTP_200_OK)

    def test_complete_lesson_rejects_score_below_threshold(self):
        response = self.client.post(
            f'/api/lessons/{self.vocabulary_lesson.pk}/complete/',
            {'evaluation_score': 50},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(
            Advancement.objects.filter(
                learner=self.learner,
                lesson=self.vocabulary_lesson,
            ).exists()
        )

    def test_complete_lesson_rejects_locked_lesson(self):
        response = self.client.post(
            f'/api/lessons/{self.grammar_lesson.pk}/complete/',
            {'evaluation_score': 80},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
