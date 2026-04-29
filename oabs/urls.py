"""
Root URL configuration for the OABS project.
All API endpoints are mounted under /api/v1/.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth.views import LogoutView
from rest_framework_simplejwt.views import TokenRefreshView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from accounts.views_front import login_view, register_view, dashboard_view, profile_view
from accounts.views_admin import admin_hospitals_view, admin_users_view

urlpatterns = [
    # ── Frontend Views ──────────────────────────────────────────────────
    path('', login_view, name='login'),
    path('register/', register_view, name='register_front'),
    path('dashboard/', dashboard_view, name='dashboard'),
    path('profile/', profile_view, name='profile'),
    
    # ── Admin Panel Views ───────────────────────────────────────────────
    path('admin-panel/hospitals/', admin_hospitals_view, name='admin_hospitals'),
    path('admin-panel/users/', admin_users_view, name='admin_users'),
    
    path('logout/', LogoutView.as_view(), name='logout'),
    
    path('hospitals/', include('hospitals.urls_front', namespace='hospitals')),
    path('appointments/', include('appointments.urls_front', namespace='appointments')),
    path('prescriptions/', include('prescriptions.urls_front', namespace='prescriptions')),

    # Django Admin
    path('admin/', admin.site.urls),

    # ── Authentication ──────────────────────────────────────────────────
    path('api/v1/auth/', include('accounts.urls')),

    # ── App APIs ────────────────────────────────────────────────────────
    path('api/v1/', include('hospitals.urls')),
    path('api/v1/', include('appointments.urls')),
    path('api/v1/', include('prescriptions.urls')),
    path('api/v1/', include('notifications.urls')),

    # ── API Documentation ───────────────────────────────────────────────
    path('api/v1/schema/', SpectacularAPIView.as_view(), name='schema'),
    path(
        'api/v1/docs/',
        SpectacularSwaggerView.as_view(url_name='schema'),
        name='swagger-ui',
    ),
    path(
        'api/v1/redoc/',
        SpectacularRedocView.as_view(url_name='schema'),
        name='redoc',
    ),

    # ── DRF Browsable API Auth ──────────────────────────────────────────
    path('api-auth/', include('rest_framework.urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
