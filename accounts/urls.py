"""
URL patterns for the accounts app.
Mounted at: /api/v1/auth/
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CustomTokenObtainPairView,
    RegisterView,
    ProfileView,
    PatientProfileView,
    ChangePasswordView,
    AdminUserViewSet,
)

router = DefaultRouter()
router.register(r'users', AdminUserViewSet, basename='admin-users')

urlpatterns = [
    # Public auth
    path('register/', RegisterView.as_view(), name='register'),
    path('token/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Authenticated user profile
    path('profile/', ProfileView.as_view(), name='profile'),
    path('profile/medical/', PatientProfileView.as_view(), name='patient-profile'),
    path('change-password/', ChangePasswordView.as_view(), name='change-password'),

    # Admin user management
    path('', include(router.urls)),
]
