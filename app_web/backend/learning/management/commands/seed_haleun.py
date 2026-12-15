from django.core.management.base import BaseCommand
from django.db import transaction

from learning.models import (
    Administrator,
    AIProvider,
    AISupportedLanguage,
    DiagnosticExam,
    GrammarLesson,
    GrammarLessonTopic,
    GrammarTopic,
    InterestCategory,
    InterestCategoryVocabulary,
    Language,
    Level,
    LLM,
    Option,
    Question,
    RoleplayLesson,
    RoleplayLessonTopic,
    RoleplayScenario,
    Unit,
    UnitExam,
    User,
    VocabularyLesson,
    VocabularyLessonTopic,
    VocabularyTopic,
)


class Command(BaseCommand):
    help = 'Seed initial HALEUN curriculum, interest categories, and AI provider data idempotently.'

    @transaction.atomic
    def handle(self, *args, **options):
        admin_user, created = User.objects.get_or_create(
            email='admin.haleun@unal.edu.co',
            defaults={
                'username': 'admin_haleun',
                'name': 'Administrador HALEUN',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password('AdminHaleun2026!')
            admin_user.save(update_fields=['password'])

        admin_profile, _ = Administrator.objects.get_or_create(
            user=admin_user,
            defaults={
                'department': 'Departamento de Lenguas Extranjeras',
                'association': 'Universidad Nacional de Colombia',
            },
        )

        english, _ = Language.objects.get_or_create(
            code='en',
            defaults={'name': 'English', 'created_by': admin_profile},
        )

        cefr_levels = [
            ('A1', 'Principiante (Breakthrough)', 'Nivel básico inicial para comunicación cotidiana.', 1),
            ('A2', 'Elemental (Waystage)', 'Comprensión de frases frecuentes y situaciones simples.', 2),
            ('B1', 'Intermedio (Threshold)', 'Desenvolvimiento en situaciones cotidianas y académicas.', 3),
            ('B2', 'Intermedio Alto (Vantage)', 'Fluidez y argumentación en contextos complejos.', 4),
        ]
        levels_by_code = {}
        for code, name, description, order in cefr_levels:
            level, _ = Level.objects.get_or_create(
                language=english,
                code=code,
                defaults={
                    'name': name,
                    'description': description,
                    'display_order': order,
                    'created_by_admin': admin_profile,
                },
            )
            levels_by_code[code] = level

        a1_level = levels_by_code['A1']
        unit_1, _ = Unit.objects.get_or_create(
            level=a1_level,
            order_index=1,
            defaults={
                'title': 'Unit 1: University Introductions',
                'objective': 'Introduce yourself and navigate basic campus interactions in English.',
                'created_by_admin': admin_profile,
            },
        )

        # Lesson 1: Vocabulary / Context
        vocab_lesson, _ = VocabularyLesson.objects.get_or_create(
            unit=unit_1,
            order_index=1,
            defaults={
                'title': 'Campus Greetings & Introductions',
                'learning_objective': 'Use essential greeting and university introduction vocabulary.',
                'created_by_admin': admin_profile,
            },
        )
        vocab_items = [
            ('Greetings', 'major', 'Field of university study', 'My major is Systems Engineering at UNAL.'),
            ('Campus', 'campus', 'University grounds and buildings', 'The central library is in the middle of campus.'),
        ]
        seeded_vocab_topics = {}
        for topic_name, word, definition, example in vocab_items:
            vt, _ = VocabularyTopic.objects.get_or_create(
                word=word,
                name=topic_name,
                defaults={
                    'definition': definition,
                    'example_sentence': example,
                    'admin': admin_profile,
                },
            )
            seeded_vocab_topics[word] = vt
            VocabularyLessonTopic.objects.get_or_create(
                vocabulary_topic=vt,
                vocabulary_lesson=vocab_lesson,
            )

        # Lesson 2: Grammar Focus
        grammar_lesson, _ = GrammarLesson.objects.get_or_create(
            unit=unit_1,
            order_index=2,
            defaults={
                'title': 'Verb To Be in Personal Statements',
                'learning_objective': 'Form affirmative and interrogative sentences using the verb to be.',
                'created_by_admin': admin_profile,
            },
        )
        gt, _ = GrammarTopic.objects.get_or_create(
            name='Verb To Be',
            rule_name='Present Simple of To Be',
            defaults={
                'structure_formula': 'Subject + am/is/are + complement',
                'admin': admin_profile,
            },
        )
        GrammarLessonTopic.objects.get_or_create(
            grammar_topic=gt,
            grammar_lesson=grammar_lesson,
        )

        # Lesson 3: Integrative Roleplay
        if not RoleplayLesson.objects.filter(unit=unit_1, order_index=3).exists():
            scenario = RoleplayScenario.objects.create(
                scenario_title='First Day at the UNAL Language Lab',
                character_role='Friendly Campus Peer Mentor',
                roleplay_context='You are a peer mentor welcoming a new UNAL student to the English lab.',
                admin=admin_profile,
            )
            roleplay_lesson = RoleplayLesson.objects.create(
                unit=unit_1,
                order_index=3,
                title='Roleplay: Meeting a Classmate on Campus',
                learning_objective='Introduce yourself, share your major, and ask simple follow-up questions.',
                created_by_admin=admin_profile,
                roleplay_scenario=scenario,
            )
            RoleplayLessonTopic.objects.get_or_create(
                topic=seeded_vocab_topics['major'],
                roleplay_lesson=roleplay_lesson,
            )

        # Sample UnitExam for Unit 1 (ADR-03)
        if not UnitExam.objects.filter(unit=unit_1).exists():
            unit_exam = UnitExam.objects.create(
                max_score=100,
                passing_score=70,
                created_by=admin_profile,
                unit=unit_1,
            )
            question, _ = Question.objects.get_or_create(
                exam=unit_exam,
                order_index=1,
                defaults={
                    'question_text': 'Which word refers to your main field of study at the university?',
                },
            )
            for option_text, is_correct in (
                ('campus', False),
                ('major', True),
                ('schedule', False),
                ('building', False),
            ):
                Option.objects.get_or_create(
                    question=question,
                    text=option_text,
                    defaults={'correct': is_correct},
                )

        # Sample DiagnosticExam for English
        if not DiagnosticExam.objects.filter(language=english).exists():
            diag_exam = DiagnosticExam.objects.create(
                max_score=100,
                passing_score=0,
                created_by=admin_profile,
                language=english,
            )
            question, _ = Question.objects.get_or_create(
                exam=diag_exam,
                order_index=1,
                defaults={
                    'question_text': 'Which sentence correctly introduces yourself in English?',
                },
            )
            for option_text, is_correct in (
                ('My name is Ana and I study Systems Engineering.', True),
                ('My name Ana is and study I Systems Engineering.', False),
                ('I name is Ana and study Systems Engineering.', False),
                ('My name is Ana and I studies Systems Engineering.', False),
            ):
                Option.objects.get_or_create(
                    question=question,
                    text=option_text,
                    defaults={'correct': is_correct},
                )

        # Interest Categories (ADR-01, FR27-FR32)
        categories_data = [
            ('University Life', 'Campus life, classes, research groups, and student clubs.'),
            ('Technology & Engineering', 'Software, AI, innovation, and engineering projects.'),
            ('Travel & Culture', 'Trips, cultural exchange, music, and everyday traditions.'),
        ]
        for cat_name, cat_desc in categories_data:
            category, _ = InterestCategory.objects.get_or_create(
                name=cat_name,
                defaults={
                    'description': cat_desc,
                    'language': english,
                    'created_by_admin': admin_profile,
                },
            )
            if cat_name == 'University Life':
                InterestCategoryVocabulary.objects.get_or_create(
                    interest_category=category,
                    vocabulary_topic=seeded_vocab_topics['major'],
                    level=a1_level,
                )
                InterestCategoryVocabulary.objects.get_or_create(
                    interest_category=category,
                    vocabulary_topic=seeded_vocab_topics['campus'],
                    level=a1_level,
                )

        # AI Providers & Models (ADR-06: Gemini active, others extensible/inactive)
        gemini_provider, _ = AIProvider.objects.get_or_create(
            slug='google-gemini',
            defaults={'name': 'Google Gemini', 'is_active': True},
        )
        AIProvider.objects.get_or_create(
            slug='openai',
            defaults={'name': 'OpenAI', 'is_active': False},
        )
        AIProvider.objects.get_or_create(
            slug='anthropic',
            defaults={'name': 'Anthropic', 'is_active': False},
        )

        gemini_flash, _ = LLM.objects.get_or_create(
            model_identifier='gemini-3.5-flash-lite',
            defaults={
                'name': 'Gemini 3.5 Flash Lite',
                'provider': gemini_provider,
                'release_year': 2025,
                'is_active': True,
                'context_window': 1048576,
                'reasoning': True,
                'parameters': 'low-latency multimodal',
            },
        )
        AISupportedLanguage.objects.get_or_create(language=english, model=gemini_flash)

        self.stdout.write(self.style.SUCCESS('HALEUN seed completed successfully.'))
