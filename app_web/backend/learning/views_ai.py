from django.db import transaction
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AIConnection, AIModel
from .permissions import IsLearner
from .services.ai_selection import ensure_selection, model_is_configured


def model_data(model, selected_id):
    return {
        "id": model.pk,
        "name": model.name,
        "identifier": model.model_identifier,
        "provider": {
            "slug": model.provider.slug,
            "name": model.provider.name,
        },
        "available": model_is_configured(model),
        "selected": model.pk == selected_id,
        "reasoning": False,
    }


class AIModelSelectionView(APIView):
    permission_classes = [IsLearner]

    def get(self, request):
        learner = request.user.learner
        connection = ensure_selection(learner)
        selected_id = connection.selected_model_id if connection else None
        models = (
            AIModel.objects.select_related("provider")
            .filter(provider__is_active=True, is_active=True)
            .order_by("provider__name", "name")
        )
        return Response({
            "models": [model_data(model, selected_id) for model in models],
            "selected_model_id": selected_id,
        })

    def patch(self, request):
        learner = request.user.learner
        try:
            model_id = int(request.data["model_id"])
        except (KeyError, TypeError, ValueError):
            return Response(
                {"detail": "model_id debe ser un entero."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        model = (
            AIModel.objects.select_related("provider")
            .filter(pk=model_id, provider__is_active=True, is_active=True)
            .first()
        )
        if model is None:
            return Response(
                {"detail": "El modelo no está disponible."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if not model_is_configured(model):
            return Response(
                {"detail": "El proveedor de este modelo no está configurado."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            AIConnection.objects.filter(learner=learner).update(is_selected=False)
            connection, _ = AIConnection.objects.get_or_create(
                learner=learner,
                provider=model.provider,
                defaults={
                    "available_tokens": 50000,
                    "selected_model": model,
                },
            )
            connection.selected_model = model
            connection.is_selected = True
            connection.save(update_fields=["selected_model", "is_selected", "updated_at"])

        return Response({
            "selected_model_id": model.pk,
            "model": model_data(model, model.pk),
        })
