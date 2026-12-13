from django.urls import path

from .views import (
    HealthCheckView,
    LogoutView,
    MeView,
    RegisterView,
    StartLowestLevelView,
)
from .views_conversation import (
    ConversationFinishView,
    ConversationStartView,
    ConversationTurnView,
    InterestCategoryListView,
)
from .views_exams import (
    ExamDetailView,
    ExamListView,
    ExamResultsView,
    ExamSubmitView,
)
from .views_lessons import (
    LessonCompleteView,
    LessonDetailView,
    LessonListView,
)

urlpatterns = [
    path('health/', HealthCheckView.as_view(), name='health-check'),
    path('auth/register/', RegisterView.as_view(), name='auth-register'),
    path('auth/logout/', LogoutView.as_view(), name='auth-logout'),
    path('auth/me/', MeView.as_view(), name='auth-me'),
    path('onboarding/start-lowest/', StartLowestLevelView.as_view(), name='onboarding-start-lowest'),
    path('conversation/start/', ConversationStartView.as_view(), name='conversation-start'),
    path('conversation/turn/', ConversationTurnView.as_view(), name='conversation-turn'),
    path('conversation/<int:pk>/finish/', ConversationFinishView.as_view(), name='conversation-finish'),
    path('interest-categories/', InterestCategoryListView.as_view(), name='interest-category-list'),
    path('lessons/', LessonListView.as_view(), name='lesson-list'),
    path('lessons/<int:pk>/', LessonDetailView.as_view(), name='lesson-detail'),
    path('lessons/<int:pk>/complete/', LessonCompleteView.as_view(), name='lesson-complete'),
    path('exams/', ExamListView.as_view(), name='exam-list'),
    path('exams/results/', ExamResultsView.as_view(), name='exam-results'),
    path('exams/<int:pk>/', ExamDetailView.as_view(), name='exam-detail'),
    path('exams/<int:pk>/submit/', ExamSubmitView.as_view(), name='exam-submit'),
]
