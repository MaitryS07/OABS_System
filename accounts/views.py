"""
API views for authentication, registration, and user management.
"""
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from django_filters.rest_framework import DjangoFilterBackend

from .models import User, PatientProfile
from .serializers import (
    CustomTokenObtainPairSerializer,
    UserRegistrationSerializer,
    UserProfileSerializer,
    PatientProfileSerializer,
    AdminUserSerializer,
    ChangePasswordSerializer,
)
from .permissions import IsAdmin, IsOwnerOrAdmin


# ── Authentication ──────────────────────────────────────────────────────────


class CustomTokenObtainPairView(TokenObtainPairView):
    """JWT Login endpoint — returns access & refresh tokens with user info."""
    serializer_class = CustomTokenObtainPairSerializer


class RegisterView(generics.CreateAPIView):
    """Patient self-registration endpoint."""
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [AllowAny]


# ── Profile Management ─────────────────────────────────────────────────────


class ProfileView(generics.RetrieveUpdateAPIView):
    """View and update the authenticated user's own profile."""
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class PatientProfileView(generics.RetrieveUpdateAPIView):
    """View and update the authenticated patient's medical profile."""
    serializer_class = PatientProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        profile, _ = PatientProfile.objects.get_or_create(user=self.request.user)
        return profile


class ChangePasswordView(generics.GenericAPIView):
    """Change password for the authenticated user."""
    serializer_class = ChangePasswordSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        return Response(
            {'detail': 'Password updated successfully.'},
            status=status.HTTP_200_OK,
        )


# ── Admin User Management ──────────────────────────────────────────────────


class AdminUserViewSet(viewsets.ModelViewSet):
    """
    Admin-only viewset for managing all users.
    Supports CRUD for users of any role (create doctors, pharmacists, etc.).
    """
    queryset = User.objects.all().select_related('patient_profile')
    serializer_class = AdminUserSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['role', 'is_active', 'is_verified', 'city', 'state']
    search_fields = ['email', 'first_name', 'last_name', 'phone']
    ordering_fields = ['date_joined', 'last_name', 'role']

    @action(detail=False, methods=['get'], url_path='patients')
    def list_patients(self, request):
        """List only patient users."""
        patients = self.get_queryset().filter(role=User.Role.PATIENT)
        page = self.paginate_queryset(patients)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(patients, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='doctors')
    def list_doctors(self, request):
        """List only doctor users."""
        doctors = self.get_queryset().filter(role=User.Role.DOCTOR)
        page = self.paginate_queryset(doctors)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(doctors, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='dashboard-stats')
    def dashboard_stats(self, request):
        """Return user statistics for the admin dashboard."""
        qs = User.objects.all()
        stats = {
            'total_users': qs.count(),
            'total_patients': qs.filter(role=User.Role.PATIENT).count(),
            'total_doctors': qs.filter(role=User.Role.DOCTOR).count(),
            'total_pharmacists': qs.filter(role=User.Role.PHARMACIST).count(),
            'total_lab_technicians': qs.filter(role=User.Role.LAB_TECH).count(),
            'active_users': qs.filter(is_active=True).count(),
            'verified_users': qs.filter(is_verified=True).count(),
        }
        return Response(stats)
