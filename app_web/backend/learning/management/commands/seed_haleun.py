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
    Topic,
    Unit,
    UnitExam,
    User,
    VocabularyLesson,
    VocabularyLessonTopic,
    VocabularyTopic,
)


CURRICULUM = {
    'A1': [
        {
            'title': 'Unit 2: Daily Routines',
            'objective': 'Talk about routines, schedules, and everyday activities.',
            'vocabulary': [
                ('Daily routines', 'wake up', 'To stop sleeping and get out of bed.', 'I wake up at six every day.'),
                ('Daily routines', 'schedule', 'A plan that shows times for activities.', 'My class schedule starts at eight.'),
                ('Daily routines', 'free time', 'Time when you are not working or studying.', 'I read in my free time.'),
            ],
            'grammar': ('Present Simple', 'Present simple for routines', 'Subject + base verb (+ s) + complement'),
            'roleplay': ('Planning a Study Day', 'Classmate', 'Plan a study day with a classmate and agree on times.', ['routine', 'schedule']),
        },
        {
            'title': 'Unit 3: Places and Directions',
            'objective': 'Ask for and give simple directions around campus and the city.',
            'vocabulary': [
                ('Places', 'library', 'A place where people read or borrow books.', 'The library is next to the laboratory.'),
                ('Directions', 'turn left', 'Move to the left at a corner.', 'Turn left at the main entrance.'),
                ('Directions', 'across from', 'On the opposite side of a street or place.', 'The cafeteria is across from the library.'),
            ],
            'grammar': ('There Is and There Are', 'There is and there are for places', 'There is + singular / There are + plural'),
            'roleplay': ('Finding a Classroom', 'Campus Guide', 'Help a new student find a classroom and a cafeteria.', ['directions', 'campus']),
        },
    ],
    'A2': [
        {
            'title': 'Unit 1: Past Experiences',
            'objective': 'Describe past experiences and important events.',
            'vocabulary': [
                ('Experiences', 'attend', 'To go to an event, class, or place.', 'I attended a conference last year.'),
                ('Experiences', 'experience', 'Something that happens to you or that you do.', 'It was a useful experience.'),
                ('Experiences', 'remember', 'To keep or bring an event back to your mind.', 'I remember my first class.'),
            ],
            'grammar': ('Past Simple', 'Past simple for completed actions', 'Subject + past verb + complement'),
            'roleplay': ('Sharing a Memorable Experience', 'Study Partner', 'Ask and answer questions about a memorable academic experience.', ['experience', 'remember']),
        },
        {
            'title': 'Unit 2: Plans and Travel',
            'objective': 'Discuss future plans, arrangements, and travel.',
            'vocabulary': [
                ('Travel', 'destination', 'The place where someone is going.', 'Our destination is Bogotá.'),
                ('Plans', 'book', 'To reserve a ticket, room, or service.', 'I need to book a hotel.'),
                ('Plans', 'trip', 'A journey to a place and back.', 'We are planning a short trip.'),
            ],
            'grammar': ('Future Plans', 'Going to and present continuous for plans', 'Subject + be + going to / verb-ing'),
            'roleplay': ('Organizing a Trip', 'Travel Companion', 'Organize a weekend trip and agree on transport and activities.', ['destination', 'book']),
        },
        {
            'title': 'Unit 3: Health and Services',
            'objective': 'Explain common health needs and request everyday services.',
            'vocabulary': [
                ('Health', 'appointment', 'A planned meeting with a professional.', 'I have a doctor appointment.'),
                ('Services', 'advice', 'An opinion about what someone should do.', 'The nurse gave me useful advice.'),
                ('Health', 'symptom', 'A change that shows you may be ill.', 'A headache is a common symptom.'),
            ],
            'grammar': ('Advice and Obligation', 'Should, have to, and must', 'Subject + should / have to / must + base verb'),
            'roleplay': ('At the Health Center', 'Receptionist', 'Describe a simple problem and arrange an appointment.', ['appointment', 'symptom']),
        },
    ],
    'B1': [
        {
            'title': 'Unit 1: Academic Life and Opinions',
            'objective': 'Express opinions and support them in academic conversations.',
            'vocabulary': [
                ('Academic life', 'research', 'A careful study of a subject.', 'Our research focuses on renewable energy.'),
                ('Opinions', 'evidence', 'Information that supports an idea.', 'The evidence supports this conclusion.'),
                ('Opinions', 'approach', 'A way of dealing with a problem or task.', 'This approach is practical.'),
            ],
            'grammar': ('Opinion Structures', 'Linking opinions and reasons', 'I believe... because... / In my view...'),
            'roleplay': ('Discussing a Campus Proposal', 'Project Teammate', 'Discuss a proposal and support your opinion with reasons.', ['research', 'evidence']),
        },
        {
            'title': 'Unit 2: Problems and Solutions',
            'objective': 'Describe problems, compare solutions, and negotiate decisions.',
            'vocabulary': [
                ('Problem solving', 'challenge', 'A difficult task or situation.', 'Limited time is a common challenge.'),
                ('Solutions', 'impact', 'The effect that something has.', 'The change could have a positive impact.'),
                ('Solutions', 'reliable', 'Able to be trusted or depended on.', 'We need a reliable solution.'),
            ],
            'grammar': ('Conditionals', 'First conditional for possible solutions', 'If + present, will + base verb'),
            'roleplay': ('Solving a Group Problem', 'Team Coordinator', 'Identify a project problem and agree on a practical solution.', ['challenge', 'impact']),
        },
        {
            'title': 'Unit 3: Work and Culture',
            'objective': 'Compare cultural practices and communicate in professional contexts.',
            'vocabulary': [
                ('Work', 'responsibility', 'A duty or task that someone must complete.', 'My responsibility is to coordinate the meeting.'),
                ('Culture', 'custom', 'A traditional way of behaving in a culture.', 'Greeting customs vary between countries.'),
                ('Communication', 'adapt', 'To change behavior for a new situation.', 'We must adapt our communication style.'),
            ],
            'grammar': ('Reported Speech', 'Reporting information and opinions', 'Subject + said/told + clause'),
            'roleplay': ('Preparing an International Meeting', 'Project Coordinator', 'Prepare a meeting with international partners and discuss cultural expectations.', ['responsibility', 'custom']),
        },
    ],
    'B2': [
        {
            'title': 'Unit 1: Debate and Argumentation',
            'objective': 'Build a clear argument and respond to opposing viewpoints.',
            'vocabulary': [
                ('Debate', 'claim', 'A statement that someone argues is true.', 'The claim needs stronger support.'),
                ('Debate', 'counterargument', 'An argument against another argument.', 'The counterargument is worth considering.'),
                ('Debate', 'perspective', 'A particular way of viewing an issue.', 'We should consider another perspective.'),
            ],
            'grammar': ('Complex Connectors', 'Although, however, therefore, and whereas', 'Although X, Y / X; however, Y'),
            'roleplay': ('University Policy Debate', 'Debate Participant', 'Present a position, challenge an argument, and reach a conclusion.', ['claim', 'counterargument']),
        },
        {
            'title': 'Unit 2: Academic Presentations',
            'objective': 'Deliver a structured presentation and explain evidence clearly.',
            'vocabulary': [
                ('Presentations', 'objective', 'The result a project or presentation aims to achieve.', 'The objective is to compare two methods.'),
                ('Presentations', 'findings', 'Results discovered through research.', 'Our findings show a clear trend.'),
                ('Presentations', 'highlight', 'To emphasize something important.', 'I would like to highlight two results.'),
            ],
            'grammar': ('Hedging', 'Expressing certainty with appropriate precision', 'It appears that... / The results may suggest...'),
            'roleplay': ('Presenting Research Results', 'Research Presenter', 'Present findings and answer questions from an academic audience.', ['findings', 'highlight']),
        },
        {
            'title': 'Unit 3: Technology and Society',
            'objective': 'Analyze complex social and technological issues with nuance.',
            'vocabulary': [
                ('Technology', 'innovation', 'A new idea, method, or technology.', 'Innovation can improve access to education.'),
                ('Society', 'inequality', 'An unfair difference between groups of people.', 'Technology may reduce or increase inequality.'),
                ('Ethics', 'privacy', 'The right to keep personal information protected.', 'Privacy is an important ethical concern.'),
            ],
            'grammar': ('Advanced Modals', 'Degrees of possibility and obligation', 'may/might/could/must + base verb'),
            'roleplay': ('Ethics Panel on Artificial Intelligence', 'Panel Expert', 'Discuss benefits, risks, and ethical responsibilities related to AI.', ['innovation', 'privacy']),
        },
    ],
}


def create_unit_lessons(unit, unit_data, admin_profile):
    vocab_lesson, _ = VocabularyLesson.objects.get_or_create(
        unit=unit,
        order_index=1,
        defaults={
            'title': f"Vocabulary: {unit_data['title'].split(': ', 1)[-1]}",
            'learning_objective': f"Use vocabulary related to {unit_data['title'].split(': ', 1)[-1].lower()}.",
            'created_by_admin': admin_profile,
        },
    )
    for name, word, definition, example in unit_data['vocabulary']:
        topic, _ = VocabularyTopic.objects.get_or_create(
            name=name,
            word=word,
            defaults={
                'definition': definition,
                'example_sentence': example,
                'admin': admin_profile,
            },
        )
        VocabularyLessonTopic.objects.get_or_create(
            vocabulary_topic=topic,
            vocabulary_lesson=vocab_lesson,
        )

    grammar_name, rule_name, formula = unit_data['grammar']
    grammar_lesson, _ = GrammarLesson.objects.get_or_create(
        unit=unit,
        order_index=2,
        defaults={
            'title': f"Grammar: {grammar_name}",
            'learning_objective': f"Apply {rule_name.lower()} in guided conversation.",
            'created_by_admin': admin_profile,
        },
    )
    grammar_topic, _ = GrammarTopic.objects.get_or_create(
        name=grammar_name,
        rule_name=rule_name,
        defaults={
            'structure_formula': formula,
            'admin': admin_profile,
        },
    )
    GrammarLessonTopic.objects.get_or_create(
        grammar_topic=grammar_topic,
        grammar_lesson=grammar_lesson,
    )

    scenario_title, character_role, context, roleplay_topics = unit_data['roleplay']
    scenario, _ = RoleplayScenario.objects.get_or_create(
        scenario_title=scenario_title,
        defaults={
            'character_role': character_role,
            'roleplay_context': context,
            'admin': admin_profile,
        },
    )
    roleplay_lesson, _ = RoleplayLesson.objects.get_or_create(
        unit=unit,
        order_index=3,
        defaults={
            'title': f"Roleplay: {scenario_title}",
            'learning_objective': unit_data['objective'],
            'created_by_admin': admin_profile,
            'roleplay_scenario': scenario,
        },
    )
    for topic_name in roleplay_topics:
        topic, _ = Topic.objects.get_or_create(
            name=topic_name,
            defaults={'admin': admin_profile},
        )
        RoleplayLessonTopic.objects.get_or_create(
            topic=topic,
            roleplay_lesson=roleplay_lesson,
        )


def create_unit_exam(unit, unit_data, admin_profile):
    exam, _ = UnitExam.objects.get_or_create(
        unit=unit,
        defaults={
            'max_score': 100,
            'passing_score': 70,
            'created_by': admin_profile,
        },
    )
    question, _ = Question.objects.get_or_create(
        exam=exam,
        order_index=1,
        defaults={
            'question_text': f"What is the main focus of {unit.title}?",
        },
    )
    Option.objects.get_or_create(
        question=question,
        text=unit_data['title'].split(': ', 1)[-1],
        defaults={'correct': True},
    )
    for text in ('A different topic', 'An unrelated activity', 'A grammar rule only'):
        Option.objects.get_or_create(
            question=question,
            text=text,
            defaults={'correct': False},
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

        for level_code, units_data in CURRICULUM.items():
            level = levels_by_code[level_code]
            for order_index, unit_data in enumerate(units_data, start=2 if level_code == 'A1' else 1):
                unit, _ = Unit.objects.get_or_create(
                    level=level,
                    order_index=order_index,
                    defaults={
                        'title': unit_data['title'],
                        'objective': unit_data['objective'],
                        'created_by_admin': admin_profile,
                    },
                )
                create_unit_lessons(unit, unit_data, admin_profile)
                create_unit_exam(unit, unit_data, admin_profile)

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
