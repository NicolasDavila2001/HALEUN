from django.conf import settings

from .gemini import GeminiAdapter
from .llm import LLMClient
from .speech import SpeechClient


def _provider(setting_name, default):
    return (getattr(settings, setting_name, "") or default).strip().lower()


def get_llm_client():
    if _provider("LLM_PROVIDER", "external") == "gemini":
        return GeminiAdapter()
    return LLMClient()


def get_speech_client():
    if _provider("SPEECH_PROVIDER", "external") == "gemini":
        return GeminiAdapter()
    return SpeechClient()
