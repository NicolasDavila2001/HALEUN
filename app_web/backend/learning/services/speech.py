import requests

from django.conf import settings


class SpeechClient:

    def __init__(self):
        self.base_url = settings.SPEECH_SERVICE_URL.rstrip("/")
        self.timeout = settings.SPEECH_SERVICE_TIMEOUT

        self.headers = {
            "X-API-Key": settings.SPEECH_API_KEY
        }

    def transcribe(self, audio, language: str = "auto") -> dict:
        response = requests.post(
            f"{self.base_url}/v1/transcriptions",
            headers=self.headers,
            files={"audio": audio},
            data={"language": language},
            timeout=self.timeout
        )

        response.raise_for_status()

        return response.json()

    def synthesize(
        self,
        text: str,
        language: str = "en",
        voice: str = "af_heart",
        speed: float = 1.0
    ) -> bytes:

        response = requests.post(
            f"{self.base_url}/v1/syntheses",
            headers=self.headers,
            json={
                "text": text,
                "language": language,
                "voice": voice,
                "speed": speed
            },
            timeout=self.timeout
        )

        response.raise_for_status()

        return response.content

    def synthesize_multilingual(
        self,
        segments: list[dict],
        speed: float = 1.0
    ) -> bytes:

        response = requests.post(
            f"{self.base_url}/v1/syntheses/multilingual",
            headers=self.headers,
            json={
                "segments": segments,
                "speed": speed
            },
            timeout=self.timeout
        )

        response.raise_for_status()

        return response.content