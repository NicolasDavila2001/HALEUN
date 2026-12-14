import requests
from django.conf import settings


class SpeechServiceError(RuntimeError):
    pass


class SpeechConfigurationClient:
    def __init__(self):
        self.base_url = settings.SPEECH_SERVICE_URL.rstrip("/")
        self.timeout = settings.SPEECH_SERVICE_TIMEOUT
        self.headers = {"X-API-Key": settings.SPEECH_API_KEY}

    def _request(self, method, path, **kwargs):
        if not self.base_url:
            raise SpeechServiceError("SPEECH_SERVICE_URL is not configured")
        try:
            response = requests.request(
                method,
                f"{self.base_url}{path}",
                headers=self.headers,
                timeout=self.timeout,
                **kwargs,
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout as exc:
            raise SpeechServiceError("Speech service timed out") from exc
        except requests.exceptions.RequestException as exc:
            detail = ""
            if exc.response is not None:
                try:
                    detail = exc.response.json().get("detail", "")
                except (ValueError, AttributeError):
                    pass
            raise SpeechServiceError(detail or "Speech service unavailable") from exc

    def status(self):
        return self._request("GET", "/v1/status")

    def configuration(self):
        return self._request("GET", "/v1/configuration")

    def update_configuration(self, configuration):
        return self._request("PUT", "/v1/configuration", json=configuration)

    def models(self):
        return self._request("GET", "/v1/stt/models")

    def capabilities(self):
        return self._request("GET", "/v1/stt/capabilities")

    def download_models(self, models):
        return self._request("POST", "/v1/stt/downloads", json={"models": models})

    def download_status(self, job_id):
        return self._request("GET", f"/v1/stt/downloads/{job_id}")
