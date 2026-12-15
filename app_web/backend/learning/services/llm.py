import requests

from django.conf import settings


class LLMClient:

    def __init__(self, base_url=None, model=None, api_key=None):
        self.base_url = (base_url or settings.LLM_BASE_URL).rstrip("/")
        self.model = model or settings.LLM_MODEL
        self.timeout = settings.LLM_TIMEOUT

        self.headers = {
            "Content-Type": "application/json"
        }

        api_key = api_key if api_key is not None else settings.LLM_API_KEY
        if api_key:
            self.headers["Authorization"] = (
                f"Bearer {api_key}"
            )

    def generate_response(
        self,
        text: str,
        system_instruction: str,
        history: list[dict] | None = None
    ) -> str:

        messages = [
            {
                "role": "system",
                "content": system_instruction
            }
        ]

        messages.extend(history or [])

        messages.append({
            "role": "user",
            "content": text
        })

        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=self.headers,
            json={
                "model": self.model,
                "messages": messages,
                "stream": False,
                "response_format": {
                    "type": "json_object"
                }
            },
            timeout=self.timeout
        )

        response.raise_for_status()

        result = response.json()

        print(
            "Resolved LLM model:",
            result.get("model", "unknown"),
            flush=True
        )

        content = result["choices"][0]["message"]["content"]

        if not content or not content.strip():
            raise RuntimeError("LLM returned an empty response")

        return content.strip()
