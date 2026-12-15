import json
from unittest import TestCase
from unittest.mock import Mock

from .services.conversation import ConversationService


class ConversationServiceTests(TestCase):
    def setUp(self):
        self.speech = Mock()
        self.llm = Mock()
        self.speech.transcribe.return_value = {
            "text": "Hello tutor",
            "language": "en",
        }
        self.llm.generate_response.return_value = json.dumps(
            {
                "segments": [
                    {"language": "es", "text": "¡Hola!"},
                    {"language": "en", "text": "How are you?"},
                ]
            }
        )
        self.speech.synthesize_multilingual.return_value = b"wav-audio"
        self.service = ConversationService(
            speech_client=self.speech,
            llm_client=self.llm,
        )

    def test_process_turn_passes_language_and_runs_pipeline(self):
        result = self.service.process_turn(
            audio=b"recorded-audio",
            system_instruction="Be a helpful tutor.",
            history=[{"role": "assistant", "content": "Welcome."}],
        )

        self.speech.transcribe.assert_called_once_with(
            b"recorded-audio",
            language="auto",
        )
        self.llm.generate_response.assert_called_once_with(
            text="Hello tutor",
            system_instruction="Be a helpful tutor.",
            history=[{"role": "assistant", "content": "Welcome."}],
        )
        self.speech.synthesize_multilingual.assert_called_once_with(
            segments=[
                {"language": "es", "text": "¡Hola!"},
                {"language": "en", "text": "How are you?"},
            ],
        )
        self.assertEqual(result["learner_text"], "Hello tutor")
        self.assertEqual(result["tutor_text"], "¡Hola! How are you?")
        self.assertEqual(result["tutor_audio"], b"wav-audio")

    def test_process_turn_rejects_empty_transcription_before_llm(self):
        self.speech.transcribe.return_value = {"text": "  "}

        with self.assertRaisesRegex(ValueError, "No speech detected"):
            self.service.process_turn(
                audio=b"recorded-audio",
                system_instruction="Be a helpful tutor.",
            )

        self.llm.generate_response.assert_not_called()
        self.speech.synthesize_multilingual.assert_not_called()

    def test_process_turn_rejects_invalid_segments_before_tts(self):
        self.llm.generate_response.return_value = json.dumps(
            {"segments": [{"language": "fr", "text": "Bonjour"}]}
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "invalid structured response",
        ):
            self.service.process_turn(
                audio=b"recorded-audio",
                system_instruction="Be a helpful tutor.",
            )

        self.speech.synthesize_multilingual.assert_not_called()

    def test_process_turn_rejects_languages_outside_supported_pair(self):
        self.speech.transcribe.return_value = {
            "text": "Bonjour",
            "language": "fr",
        }

        with self.assertRaisesRegex(
            ValueError,
            "Only English and Spanish audio are supported",
        ):
            self.service.process_turn(
                audio=b"recorded-audio",
                system_instruction="Be a helpful tutor.",
            )

        self.llm.generate_response.assert_not_called()
