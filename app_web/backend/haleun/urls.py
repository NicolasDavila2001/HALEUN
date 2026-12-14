from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenRefreshView

from learning.views import HaleunTokenObtainPairView, HealthCheckView

urlpatterns = [
    path('health', HealthCheckView.as_view(), name='health-check-root'),
    path('admin/', admin.site.urls),
    path('api/', include('learning.urls')),
    path('api/auth/token/', HaleunTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
