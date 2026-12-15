from django.conf import settings

from .gemini import GeminiAdapter
from .llm import LLMClient
from .speech import SpeechClient


def _provider(setting_name, default):
    return (getattr(settings, setting_name, "") or default).strip().lower()


def _selected_connection(learner):
    if learner is None:
        return None
    connection = (
        learner.ai_connections
        .select_related("provider", "selected_model")
        .filter(is_selected=True)
        .first()
    )
    if connection is None:
        connection = (
            learner.ai_connections
            .select_related("provider", "selected_model")
            .first()
        )
    return connection if connection and connection.selected_model else None


def get_llm_client(learner=None):
    connection = _selected_connection(learner)
    if connection is not None:
        provider = connection.provider.slug
        model = connection.selected_model.model_identifier
        custom_key = connection.get_api_key() if connection.has_custom_api_key else None
        if provider == "google-gemini":
            return GeminiAdapter(llm_model=model, api_key=custom_key)
        if provider == "kilo-gateway":
            return LLMClient(model=model, api_key=custom_key)

    if _provider("LLM_PROVIDER", "external") == "gemini":
        return GeminiAdapter()
    return LLMClient()


def get_speech_client():
    if _provider("SPEECH_PROVIDER", "external") == "gemini":
        return GeminiAdapter()
    return SpeechClient()
