from .speech import SpeechClient
from .llm import LLMClient


class ConversationService:

    def __init__(
        self,
        speech_client=None,
        llm_client=None
    ):
        self.speech = (
            speech_client
            if speech_client is not None
            else SpeechClient()
        )

        self.llm = (
            llm_client
            if llm_client is not None
            else LLMClient()
        )

    def process_turn(
        self,
        audio,
        system_instruction: str,
        history: list[dict] | None = None,
        language: str = "en"
    ) -> dict:

        # Speech-to-Text
        transcription = self.speech.transcribe(
            audio,
            language=language
        )

        learner_text = transcription["text"].strip()

        if not learner_text:
            raise ValueError("No speech detected")

        # Generate tutor response
        tutor_text = self.llm.generate_response(
            text=learner_text,
            system_instruction=system_instruction,
            history=history
        )

        if len(tutor_text) > 1000:
            raise ValueError("LLM response exceeds TTS limit")

        # Text-to-Speech
        tutor_audio = self.speech.synthesize(
            text=tutor_text,
            language=language
        )

        return {
            "learner_text": learner_text,
            "tutor_text": tutor_text,
            "tutor_audio": tutor_audio
        }
