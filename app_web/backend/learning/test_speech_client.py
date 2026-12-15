from unittest.mock import Mock, patch

import requests
from django.test import SimpleTestCase, override_settings

from .services.speech import SpeechClient


@override_settings(
    SPEECH_SERVICE_URL="http://speech-service:8001/",
    SPEECH_SERVICE_TIMEOUT=17,
    SPEECH_API_KEY="test-speech-key",
)
class SpeechClientTests(SimpleTestCase):
    def setUp(self):
        self.client = SpeechClient()

    @patch("learning.services.speech.requests.post")
    def test_transcribe_sends_audio_and_auto_language(self, post):
        response = Mock()
        response.json.return_value = {
            "text": "I have una clase",
            "language": "en",
        }
        post.return_value = response

        result = self.client.transcribe(
            audio=("learner.webm", b"audio", "audio/webm"),
            language="auto",
        )

        post.assert_called_once_with(
            "http://speech-service:8001/v1/transcriptions",
            headers={"X-API-Key": "test-speech-key"},
            files={
                "audio": ("learner.webm", b"audio", "audio/webm"),
            },
            data={"language": "auto"},
            timeout=17,
        )
        response.raise_for_status.assert_called_once_with()
        self.assertEqual(result["text"], "I have una clase")

    @patch("learning.services.speech.requests.post")
    def test_synthesize_multilingual_sends_ordered_segments(self, post):
        response = Mock(content=b"wav-response")
        post.return_value = response
        segments = [
            {"language": "es", "text": "Puedes decir:"},
            {"language": "en", "text": "I have a class tomorrow."},
        ]

        result = self.client.synthesize_multilingual(segments, speed=0.9)

        post.assert_called_once_with(
            "http://speech-service:8001/v1/syntheses/multilingual",
            headers={"X-API-Key": "test-speech-key"},
            json={"segments": segments, "speed": 0.9},
            timeout=17,
        )
        self.assertEqual(result, b"wav-response")

    @patch("learning.services.speech.requests.post")
    def test_http_errors_are_propagated_to_conversation_layer(self, post):
        post.side_effect = requests.exceptions.Timeout("speech timeout")

        with self.assertRaises(requests.exceptions.Timeout):
            self.client.transcribe(audio=b"audio", language="auto")
