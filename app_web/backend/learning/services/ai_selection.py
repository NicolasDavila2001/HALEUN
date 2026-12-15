from django.conf import settings
from django.db import transaction

from ..models import AIConnection, AIModel


def default_provider_slug():
    provider = (getattr(settings, "DEFAULT_LLM_PROVIDER", "external") or "external").lower()
    return "google-gemini" if provider == "gemini" else "kilo-gateway"


def get_default_model():
    provider_slug = default_provider_slug()
    model_identifier = getattr(settings, "DEFAULT_LLM_MODEL", "")
    model = (
        AIModel.objects.select_related("provider")
        .filter(
            provider__slug=provider_slug,
            provider__is_active=True,
            is_active=True,
            model_identifier=model_identifier,
        )
        .first()
    )
    return model or (
        AIModel.objects.select_related("provider")
        .filter(provider__slug=provider_slug, provider__is_active=True, is_active=True)
        .order_by("id")
        .first()
    )


@transaction.atomic
def ensure_selection(learner):
    connection = (
        learner.ai_connections.select_related("provider", "selected_model")
        .filter(is_selected=True)
        .first()
    )
    if connection and connection.selected_model:
        return connection

    connection = (
        learner.ai_connections.select_related("provider", "selected_model")
        .filter(selected_model__isnull=False)
        .order_by("id")
        .first()
    )
    if connection:
        learner.ai_connections.update(is_selected=False)
        connection.is_selected = True
        connection.save(update_fields=["is_selected", "updated_at"])
        return connection

    model = get_default_model()
    if model is None:
        return None
    connection, _ = AIConnection.objects.get_or_create(
        learner=learner,
        provider=model.provider,
        defaults={
            "selected_model": model,
            "is_selected": True,
            "available_tokens": getattr(settings, "DEFAULT_INITIAL_TOKENS", 50000),
        },
    )
    if connection.selected_model_id != model.pk:
        connection.selected_model = model
        connection.is_selected = True
        connection.save(update_fields=["selected_model", "is_selected", "updated_at"])
    return connection


def model_is_configured(model):
    if model.provider.slug == "google-gemini":
        return bool(getattr(settings, "GEMINI_API_KEY", "").strip())
    return bool(getattr(settings, "LLM_BASE_URL", "").strip())
