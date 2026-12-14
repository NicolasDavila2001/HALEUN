from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .permissions import CanManageSpeechService
from .services.speech_configuration import SpeechConfigurationClient, SpeechServiceError


class SpeechServiceView(APIView):
    permission_classes = [CanManageSpeechService]

    def get_client(self):
        return SpeechConfigurationClient()

    def get(self, request):
        try:
            return Response(self.get_client().status())
        except SpeechServiceError as error:
            return Response({"detail": str(error)}, status=status.HTTP_502_BAD_GATEWAY)


class SpeechConfigurationView(SpeechServiceView):
    def get(self, request):
        try:
            return Response(self.get_client().configuration())
        except SpeechServiceError as error:
            return Response({"detail": str(error)}, status=status.HTTP_502_BAD_GATEWAY)

    def put(self, request):
        try:
            return Response(self.get_client().update_configuration(request.data))
        except SpeechServiceError as error:
            return Response({"detail": str(error)}, status=status.HTTP_502_BAD_GATEWAY)


class SpeechModelsView(SpeechServiceView):
    def get(self, request):
        try:
            return Response(self.get_client().models())
        except SpeechServiceError as error:
            return Response({"detail": str(error)}, status=status.HTTP_502_BAD_GATEWAY)

    def post(self, request):
        models = request.data.get("models")
        if not isinstance(models, list) or not models:
            return Response(
                {"detail": "models debe ser una lista no vacía."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            return Response(
                self.get_client().download_models(models),
                status=status.HTTP_202_ACCEPTED,
            )
        except SpeechServiceError as error:
            return Response({"detail": str(error)}, status=status.HTTP_502_BAD_GATEWAY)


class SpeechCapabilitiesView(SpeechServiceView):
    def get(self, request):
        try:
            return Response(self.get_client().capabilities())
        except SpeechServiceError as error:
            return Response({"detail": str(error)}, status=status.HTTP_502_BAD_GATEWAY)


class SpeechDownloadStatusView(SpeechServiceView):
    def get(self, request, job_id):
        try:
            return Response(self.get_client().download_status(job_id))
        except SpeechServiceError as error:
            return Response({"detail": str(error)}, status=status.HTTP_502_BAD_GATEWAY)
