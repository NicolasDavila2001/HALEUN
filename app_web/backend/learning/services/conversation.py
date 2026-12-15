
import logging
import json
import time

from .clients import get_llm_client, get_speech_client

logger = logging.getLogger(__name__)


class ConversationService:

    def __init__(
        self,
        speech_client=None,
        llm_client=None,
        learner=None,
    ):
        self.speech = (
            speech_client
            if speech_client is not None
            else get_speech_client()
        )

        self.llm = (
            llm_client
            if llm_client is not None
            else get_llm_client(learner=learner)
        )

    def process_turn(
        self,
        audio,
        system_instruction: str,
        history: list[dict] | None = None,
        language: str = "auto"
    ) -> dict:

        started_at = time.perf_counter()
        logger.info("Conversation turn: starting STT")
        transcription = self.speech.transcribe(
            audio,
            language=language,
        )
        logger.info(
            "Conversation turn: STT completed in %.2fs",
            time.perf_counter() - started_at,
        )

        learner_text = transcription["text"].strip()

        if not learner_text:
            raise ValueError("No speech detected")

        detected_language = transcription.get("language")
        if detected_language and detected_language not in ("en", "es"):
            raise ValueError("Only English and Spanish audio are supported")

        llm_started_at = time.perf_counter()
        logger.info("Conversation turn: starting LLM")
        raw_response = self.llm.generate_response(
            text=learner_text,
            system_instruction=system_instruction,
            history=history
        )
        logger.info(
            "Conversation turn: LLM completed in %.2fs",
            time.perf_counter() - llm_started_at,
        )

        # Deserialize and validate structured response
        try:

            response_data = json.loads(raw_response)

            segments = response_data["segments"]

            if not isinstance(segments, list):
                raise ValueError("Invalid segments array")

            if not 1 <= len(segments) <= 20:
                raise ValueError("Invalid segment count")

            for segment in segments:

                if not isinstance(segment, dict):
                    raise ValueError("Invalid segment")

                if segment.get("language") not in ("en", "es"):
                    raise ValueError("Unsupported language")

                text = segment.get("text")

                if not isinstance(text, str) or not text.strip():
                    raise ValueError("Invalid segment text")

                if len(text) > 1000:
                    raise ValueError("Segment exceeds TTS limit")

                segment["text"] = text.strip()

            tutor_text = " ".join(
                segment["text"]
                for segment in segments
            )

            if len(tutor_text) > 1000:
                raise ValueError("Response exceeds TTS limit")

        except (ValueError, KeyError, TypeError) as error:

            logger.exception(
                "Invalid structured LLM response"
            )

            raise RuntimeError(
                "LLM returned an invalid structured response"
            ) from error

        tts_started_at = time.perf_counter()
        logger.info("Conversation turn: starting TTS")
        tutor_audio = self.speech.synthesize_multilingual(
            segments=segments
        )
        logger.info(
            "Conversation turn: TTS completed in %.2fs",
            time.perf_counter() - tts_started_at,
        )

        return {
            "learner_text": learner_text,
            "tutor_text": tutor_text,
            "tutor_audio": tutor_audio
        }
