import io
import re
import wave

from django.conf import settings
from google import genai
from google.genai import errors, types


DEFAULT_AUDIO_MIME_TYPE = "audio/webm"
DEFAULT_SAMPLE_RATE = 24000


class GeminiAdapterError(RuntimeError):
    pass


class GeminiAdapter:

    def __init__(
        self,
        client=None,
        llm_model=None,
        stt_model=None,
        tts_model=None,
        voice=None,
        api_key=None,
    ):
        self._client = client
        self._api_key = api_key
        self.llm_model = llm_model or getattr(
            settings,
            "GEMINI_LLM_MODEL",
            getattr(settings, "GEMINI_DEFAULT_MODEL", "gemini-3.5-flash-lite"),
        )
        self.stt_model = stt_model or getattr(
            settings, "GEMINI_STT_MODEL", "gemini-3.5-transcribe"
        )
        self.tts_model = tts_model or getattr(
            settings, "GEMINI_TTS_MODEL", "gemini-3.8-flash-tts"
        )
        self.voice = voice or getattr(settings, "GEMINI_TTS_VOICE", "Kore")

    @property
    def client(self):
        if self._client is None:
            key = self._api_key
            if key is None:
                key = getattr(settings, "GEMINI_API_KEY", "")
            key = (key or "").strip()
            if not key:
                raise GeminiAdapterError("GEMINI_API_KEY is not configured")
            self._client = genai.Client(api_key=key)
        return self._client

    def generate_response(self, text, system_instruction, history=None):
        response = self._call(
            model=self.llm_model,
            contents=self._build_contents(history, text),
            config=types.GenerateContentConfig(
                system_instruction=system_instruction
            ),
        )

        answer = (getattr(response, "text", None) or "").strip()
        if not answer:
            raise GeminiAdapterError("Gemini returned an empty response")

        return answer

    def transcribe(self, audio, language="auto"):
        data, mime_type = self._read_audio(audio)
        if not data:
            raise GeminiAdapterError("Audio payload is empty")

        prompt = (
            "Transcribe this audio verbatim and return only the transcript "
            "without commentary or formatting."
        )
        if language and language != "auto":
            prompt = (
                f"Transcribe this audio spoken in language code '{language}' "
                "verbatim and return only the transcript without commentary "
                "or formatting."
            )

        response = self._call(
            model=self.stt_model,
            contents=[types.Part.from_bytes(data=data, mime_type=mime_type), prompt],
            config=types.GenerateContentConfig(temperature=0),
        )

        return {"text": (getattr(response, "text", None) or "").strip()}

    def synthesize(self, text, language="en", voice=None, speed=1.0):
        response = self._call(
            model=self.tts_model,
            contents=text,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name=voice or self.voice
                        )
                    )
                ),
            ),
        )

        audio, sample_rate = self._extract_audio(response)
        return self._pcm_to_wav(audio, sample_rate=sample_rate)

    def synthesize_multilingual(self, segments, speed=1.0):
        """Synthesize language-separated segments and combine them into one WAV."""
        chunks = []
        sample_rate = DEFAULT_SAMPLE_RATE

        for segment in segments:
            wav_bytes = self.synthesize(
                text=segment["text"],
                language=segment["language"],
                speed=speed,
            )
            with wave.open(io.BytesIO(wav_bytes), "rb") as reader:
                if reader.getnchannels() != 1 or reader.getsampwidth() != 2:
                    raise GeminiAdapterError("Gemini returned an incompatible audio format")
                sample_rate = reader.getframerate()
                chunks.append(reader.readframes(reader.getnframes()))

        if not chunks:
            raise GeminiAdapterError("No audio segments were generated")

        silence = b"\x00\x00" * int(sample_rate * 0.15)
        output = io.BytesIO()
        with wave.open(output, "wb") as writer:
            writer.setnchannels(1)
            writer.setsampwidth(2)
            writer.setframerate(sample_rate)
            writer.writeframes(silence.join(chunks))
        return output.getvalue()

    def _call(self, **kwargs):
        try:
            return self.client.models.generate_content(**kwargs)
        except errors.APIError as exc:
            raise GeminiAdapterError(f"Gemini API error: {exc}") from exc
        except Exception as exc:
            raise GeminiAdapterError(f"Gemini request failed: {exc}") from exc

    @staticmethod
    def _build_contents(history, text):
        contents = []
        for message in history or []:
            if not isinstance(message, dict):
                continue
            content = message.get("content")
            if not isinstance(content, str) or not content.strip():
                continue
            role = "user" if message.get("role") == "user" else "model"
            contents.append(
                types.Content(role=role, parts=[types.Part(text=content)])
            )

        contents.append(types.Content(role="user", parts=[types.Part(text=text)]))
        return contents

    @staticmethod
    def _read_audio(audio):
        if hasattr(audio, "read"):
            data = audio.read()
        elif isinstance(audio, (bytes, bytearray)):
            data = bytes(audio)
        else:
            raise GeminiAdapterError("Unsupported audio payload")

        mime_type = getattr(audio, "content_type", None) or DEFAULT_AUDIO_MIME_TYPE
        mime_type = mime_type.split(";", 1)[0].strip() or DEFAULT_AUDIO_MIME_TYPE
        return data, GeminiAdapter._sniff_mime_type(data, mime_type)

    @staticmethod
    def _sniff_mime_type(data, fallback):
        if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
            return "audio/wav"
        if data[:4] == b"OggS":
            return "audio/ogg"
        if data[:4] == b"fLaC":
            return "audio/flac"
        if data[:3] == b"ID3" or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
            return "audio/mpeg"
        if data[:4] == b"\x1aE\xdf\xa3":
            return "audio/webm"
        return fallback

    @staticmethod
    def _extract_audio(response):
        for candidate in getattr(response, "candidates", None) or []:
            content = getattr(candidate, "content", None)
            for part in getattr(content, "parts", None) or []:
                inline = getattr(part, "inline_data", None)
                if inline is not None and getattr(inline, "data", None):
                    mime_type = getattr(inline, "mime_type", "") or ""
                    match = re.search(r"rate=(\d+)", mime_type)
                    sample_rate = (
                        int(match.group(1)) if match else DEFAULT_SAMPLE_RATE
                    )
                    return inline.data, sample_rate

        raise GeminiAdapterError("Gemini returned no audio data")

    @staticmethod
    def _pcm_to_wav(
        pcm, sample_rate=DEFAULT_SAMPLE_RATE, channels=1, sample_width=2
    ):
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as writer:
            writer.setnchannels(channels)
            writer.setsampwidth(sample_width)
            writer.setframerate(sample_rate)
            writer.writeframes(pcm)
        return buffer.getvalue()
