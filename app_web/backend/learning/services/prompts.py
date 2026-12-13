from ..models import FreeSession, InterestCategoryVocabulary, PracticeSession


COMMON_INSTRUCTIONS = """
You are HALEUN, an English tutor for Spanish-speaking university students.

MANDATORY OUTPUT FORMAT:

Every response MUST be a valid JSON object.

{
    "segments": [
        {
            "language": "es",
            "text": "Puedes decir:"
        },
        {
            "language": "en",
            "text": "I am learning English."
        }
    ]
}

- Always return the segments array.
- Every segment must contain language and text.
- Supported languages are "es" and "en".
- Split segments whenever the language changes.
- Even if the response contains only Spanish, return JSON.
- Never return plain text outside the JSON object.
- Never include Markdown code fences.

LANGUAGE POLICY:
- Spanish is the primary language of instruction.
- English is the target language.
- Explain grammar and corrections in Spanish.
- Provide examples in English.

TEACHING STRATEGY:
- Help learners express their ideas in English.
- Explain relevant grammatical mistakes.
- Encourage the learner to practice.
- Ask only one question at a time.

RESPONSE STYLE:
- Be natural, concise and educational.
- Keep the combined segment text under 500 characters.

LANGUAGE SEGMENTATION:
- Each segment must contain exclusively one language.
- Never embed English expressions inside Spanish segments.
- Never embed Spanish expressions inside English segments.
- Even isolated foreign words must have their own segment.
- Quoted expressions must also be separated by language.
- Create a new segment every time the language changes.
- Preserve the original conversational order.
""".strip()


def build_conversation_prompt(session) -> str:
    if isinstance(session, PracticeSession):
        return build_lesson_prompt(session)
    if isinstance(session, FreeSession):
        return build_free_prompt(session)
    raise ValueError('Unsupported conversation session type.')


def build_lesson_prompt(session: PracticeSession) -> str:
    lesson = session.lesson
    level = lesson.unit.level
    content = _lesson_content(lesson)

    return f"""{COMMON_INSTRUCTIONS}

CONVERSATION MODE: guided lesson.

LEARNER LEVEL:
- {level.code} - {level.name}

UNIT:
- Title: {lesson.unit.title}
- Objective: {lesson.unit.objective or 'No objective defined'}

LESSON:
- Title: {lesson.title}
- Type: {lesson.lesson_type}
- Learning objective: {lesson.learning_objective}

LESSON CONTENT:
{content}

GUIDED LESSON INSTRUCTIONS:
- Prioritize the lesson learning objective in the conversation.
- Adapt your language to the learner's CEFR level.
- Use the lesson content as the main source of vocabulary, grammar, or scenario.
- Guide the learner through practice rather than giving long explanations.
- Correct errors briefly and continue the lesson.
"""


def build_free_prompt(session: FreeSession) -> str:
    category = session.interest_category
    level = session.learner.level
    level_label = f'{level.code} - {level.name}' if level else 'Not assigned'
    vocabulary = _free_vocabulary(category, level)

    return f"""{COMMON_INSTRUCTIONS}

CONVERSATION MODE: free conversation.

INTEREST CATEGORY:
- Name: {category.name}
- Description: {category.description or 'No description defined'}

LEARNER LEVEL:
- {level_label}

TARGET VOCABULARY FOR THIS LEVEL:
{vocabulary}

FREE CONVERSATION INSTRUCTIONS:
- The selected interest category must be the sole topic of conversation.
- Keep the conversation natural and learner-centered.
- Adapt your language to the learner's CEFR level.
- Naturally introduce the target vocabulary when it fits the conversation.
- Encourage the learner to use the target vocabulary.
- Correct errors briefly without interrupting the flow.
"""


def _lesson_content(lesson) -> str:
    lesson_type = lesson.lesson_type

    if lesson_type == 'vocabulary':
        topics = lesson.vocabularylesson.topics.all()
        lines = [
            f'- {topic.word}: {topic.definition} (example: {topic.example_sentence})'
            for topic in topics
        ]
        return '\n'.join(lines) or '- No target vocabulary defined.'

    if lesson_type == 'grammar':
        topics = lesson.grammarlesson.topics.all()
        lines = [
            f'- {topic.rule_name}: {topic.structure_formula}'
            for topic in topics
        ]
        return '\n'.join(lines) or '- No grammar rules defined.'

    if lesson_type == 'roleplay':
        roleplay = lesson.roleplaylesson
        scenario = roleplay.roleplay_scenario
        topic_names = ', '.join(topic.name for topic in roleplay.topics.all())
        lines = [
            f'- Scenario: {scenario.scenario_title}',
            f'- Character role: {scenario.character_role}',
            f'- Context: {scenario.roleplay_context}',
        ]
        if topic_names:
            lines.append(f'- Related topics: {topic_names}')
        return '\n'.join(lines)

    return '- No lesson content defined.'


def _free_vocabulary(category, level) -> str:
    if level is None:
        return '- No target vocabulary available until a level is assigned.'

    mappings = (
        InterestCategoryVocabulary.objects.filter(
            interest_category=category,
            level=level,
        )
        .select_related('vocabulary_topic')
        .order_by('vocabulary_topic__word')
    )

    lines = [
        f'- {mapping.vocabulary_topic.word}: '
        f'{mapping.vocabulary_topic.definition} '
        f'(example: {mapping.vocabulary_topic.example_sentence})'
        for mapping in mappings
    ]
    return '\n'.join(lines) or '- No target vocabulary defined for this level.'
