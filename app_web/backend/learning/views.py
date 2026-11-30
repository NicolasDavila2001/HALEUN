from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckView(APIView):
    """Public health check endpoint for Docker and service monitoring."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            {'status': 'ok', 'service': 'haleun-backend'},
            status=status.HTTP_200_OK,
        )
