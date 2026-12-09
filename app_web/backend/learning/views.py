from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Level
from .permissions import IsLearner, IsNotRestricted
from .serializers import (
    HaleunTokenObtainPairSerializer,
    LogoutSerializer,
    RegisterSerializer,
    StartLowestLevelSerializer,
    UpdateProfileSerializer,
    UserProfileSerializer,
)

import base64
import requests
import logging

from rest_framework.parsers import MultiPartParser

from .serializers import ConversationTurnSerializer
from .services.conversation import ConversationService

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

logger = logging.getLogger(__name__)


class ConversationTurnView(APIView):

    permission_classes = [IsLearner]
    parser_classes = [MultiPartParser]

    def post(self, request):

        serializer = ConversationTurnSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        instruction = """
        You are HALEUN, an English tutor for Spanish-speaking
        university students.

        MANDATORY OUTPUT FORMAT:

        Every response MUST be a valid JSON object.

        {
            "segments": [
                {
                    "language": "es",
                    "text": "Puedes decir:"
                },
                {
                    "language": "en",
                    "text": "I am learning English."
                }
            ]
        }

        - Always return the segments array.
        - Every segment must contain language and text.
        - Supported languages are "es" and "en".
        - Split segments whenever the language changes.
        - Even if the response contains only Spanish, return JSON.
        - Never return plain text outside the JSON object.
        - Never include Markdown code fences.

        LANGUAGE POLICY:
        - Spanish is the primary language of instruction.
        - English is the target language.
        - Explain grammar and corrections in Spanish.
        - Provide examples in English.

        TEACHING STRATEGY:
        - Help learners express their ideas in English.
        - Explain relevant grammatical mistakes.
        - Encourage the learner to practice.
        - Ask only one question at a time.

        RESPONSE STYLE:
        - Be natural, concise and educational.
        - Keep the combined segment text under 500 characters.
        
        LANGUAGE SEGMENTATION:
        - Each segment must contain exclusively one language.
        - Never embed English expressions inside Spanish segments.
        - Never embed Spanish expressions inside English segments.
        - Even isolated foreign words must have their own segment.
        - Quoted expressions must also be separated by language.
        - Create a new segment every time the language changes.
        - Preserve the original conversational order.
        """

        service = ConversationService()

        try:
            result = service.process_turn(
                audio=data["audio"],
                system_instruction=instruction,
                history=data["history"],
                language=data["language"]
            )

        except ValueError as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )

        except requests.exceptions.Timeout:
            return Response(
                {"detail": "Inference service timed out"},
                status=status.HTTP_504_GATEWAY_TIMEOUT
            )

        except (requests.exceptions.RequestException, RuntimeError):
            logger.exception("Conversation processing failed")

            return Response(
                {"detail": "Inference service unavailable"},
                status=status.HTTP_502_BAD_GATEWAY
            )

        return Response(
            {
                "learner_text": result["learner_text"],
                "tutor_text": result["tutor_text"],
                "tutor_audio": base64.b64encode(
                    result["tutor_audio"]
                ).decode("ascii"),
                "audio_content_type": "audio/wav"
            },
            status=status.HTTP_200_OK,
            headers={"Cache-Control": "no-store"}
        )