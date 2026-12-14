from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import login

from .models import Level
from .permissions import IsAdministrator, IsLearner, IsNotRestricted
from .serializers import (
    HaleunTokenObtainPairSerializer,
    LogoutSerializer,
    RegisterSerializer,
    StartLowestLevelSerializer,
    UpdateProfileSerializer,
    UserProfileSerializer,
)

class HealthCheckView(APIView):
    """Public health check endpoint for Docker and service monitoring."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            {'status': 'ok', 'service': 'haleun-backend'},
            status=status.HTTP_200_OK,
        )


class HaleunTokenObtainPairView(TokenObtainPairView):
    """JWT login endpoint normalizing institutional email and embedding user profile."""

    serializer_class = HaleunTokenObtainPairSerializer


class RegisterView(APIView):
    """Register a new UNAL learner account and issue JWT tokens (US01, FR02)."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': UserProfileSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LogoutView(APIView):
    """Blacklist the provided refresh token on logout."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Sesión cerrada correctamente.'}, status=status.HTTP_200_OK)


class AdminSessionView(APIView):
    """Bridge the JWT-authenticated admin into Django admin session auth."""

    permission_classes = [IsAdministrator]

    def post(self, request):
        user = request.user
        if not user.is_staff:
            user.is_staff = True
            user.save(update_fields=['is_staff'])
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        return Response({'detail': 'Sesión administrativa iniciada.'}, status=status.HTTP_200_OK)


class MeView(APIView):
    """Retrieve or update the authenticated user's profile."""

    permission_classes = [IsNotRestricted]

    def get(self, request):
        return Response(UserProfileSerializer(request.user).data, status=status.HTTP_200_OK)

    def patch(self, request):
        serializer = UpdateProfileSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = request.user
        if 'name' in data:
            user.name = data['name']
            user.save(update_fields=['name'])

        if 'program' in data and user.is_learner:
            user.learner.program = data['program']
            user.learner.save(update_fields=['program'])

        return Response(UserProfileSerializer(user).data, status=status.HTTP_200_OK)


class StartLowestLevelView(APIView):
    """Assign the lowest CEFR difficulty level (e.g. A1) to complete onboarding (US05b, FR08)."""

    permission_classes = [IsLearner]

    def post(self, request):
        serializer = StartLowestLevelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        language_code = serializer.validated_data['language_code']

        lowest_level = (
            Level.objects.filter(language__code__iexact=language_code)
            .order_by('display_order')
            .first()
        )
        if lowest_level is None:
            return Response(
                {'detail': f'No hay niveles configurados para el idioma "{language_code}".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        learner = request.user.learner
        learner.level = lowest_level
        learner.save(update_fields=['level'])

        return Response(UserProfileSerializer(request.user).data, status=status.HTTP_200_OK)
