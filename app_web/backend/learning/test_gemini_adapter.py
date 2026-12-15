import io
import wave
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from .services.gemini import GeminiAdapter, GeminiAdapterError


class GeminiAdapterTests(TestCase):
    def test_generate_response_uses_configured_model_and_returns_text(self):
        response = SimpleNamespace(text='{"segments": []}')
        client = SimpleNamespace(
            models=SimpleNamespace(generate_content=Mock(return_value=response))
        )
        adapter = GeminiAdapter(client=client, llm_model="gemini-test")

        result = adapter.generate_response(
            text="Hello",
            system_instruction="Answer as a tutor.",
            history=[{"role": "assistant", "content": "Welcome."}],
        )

        self.assertEqual(result, '{"segments": []}')
        call = client.models.generate_content.call_args
        self.assertEqual(call.kwargs["model"], "gemini-test")
        contents = call.kwargs["contents"]
        self.assertEqual(contents[-1].parts[0].text, "Hello")

    def test_generate_response_rejects_empty_response(self):
        client = SimpleNamespace(
            models=SimpleNamespace(
                generate_content=Mock(return_value=SimpleNamespace(text="  "))
            )
        )
        adapter = GeminiAdapter(client=client)

        with self.assertRaisesRegex(GeminiAdapterError, "empty response"):
            adapter.generate_response("Hello", "Tutor")

    def test_transcribe_rejects_empty_audio(self):
        adapter = GeminiAdapter(client=Mock())

        with self.assertRaisesRegex(GeminiAdapterError, "Audio payload is empty"):
            adapter.transcribe(b"")

    def test_pcm_to_wav_returns_mono_16_bit_audio(self):
        wav_bytes = GeminiAdapter._pcm_to_wav(
            b"\x00\x00\x01\x00",
            sample_rate=16000,
        )

        with wave.open(io.BytesIO(wav_bytes), "rb") as reader:
            self.assertEqual(reader.getnchannels(), 1)
            self.assertEqual(reader.getsampwidth(), 2)
            self.assertEqual(reader.getframerate(), 16000)
            self.assertEqual(reader.readframes(reader.getnframes()), b"\x00\x00\x01\x00")

    def test_synthesize_multilingual_combines_segments_in_order(self):
        adapter = GeminiAdapter(client=Mock())
        first = GeminiAdapter._pcm_to_wav(b"\x01\x00", sample_rate=8000)
        second = GeminiAdapter._pcm_to_wav(b"\x02\x00", sample_rate=8000)

        with patch.object(adapter, "synthesize", side_effect=[first, second]) as synthesize:
            result = adapter.synthesize_multilingual(
                [
                    {"language": "es", "text": "Hola"},
                    {"language": "en", "text": "Hello"},
                ]
            )

        self.assertEqual(synthesize.call_count, 2)
        self.assertEqual(synthesize.call_args_list[0].kwargs["language"], "es")
        self.assertEqual(synthesize.call_args_list[1].kwargs["language"], "en")
        with wave.open(io.BytesIO(result), "rb") as reader:
            self.assertEqual(reader.getnchannels(), 1)
            self.assertEqual(reader.getsampwidth(), 2)
            self.assertEqual(reader.getframerate(), 8000)
            frames = reader.readframes(reader.getnframes())
        self.assertTrue(frames.startswith(b"\x01\x00"))
        self.assertTrue(frames.endswith(b"\x02\x00"))
