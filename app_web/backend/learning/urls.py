from django.urls import path

from .views import (
    HealthCheckView,
    LogoutView,
    MeView,
    RegisterView,
    StartLowestLevelView,
    ConversationTurnView,
)

urlpatterns = [
    path('health/', HealthCheckView.as_view(), name='health-check'),
    path('auth/register/', RegisterView.as_view(), name='auth-register'),
    path('auth/logout/', LogoutView.as_view(), name='auth-logout'),
    path('auth/me/', MeView.as_view(), name='auth-me'),
    path('onboarding/start-lowest/', StartLowestLevelView.as_view(), name='onboarding-start-lowest'),
    path('conversation/turn/', ConversationTurnView.as_view(), name='conversation-turn'),
]
