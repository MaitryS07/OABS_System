"""
API views for Hospital, Department, Doctor, and Availability management.
"""
from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import Hospital, Department, DoctorProfile, DoctorAvailability
from .serializers import (
    HospitalSerializer,
    DepartmentSerializer,
    DoctorProfileSerializer,
    DoctorProfileCreateUpdateSerializer,
    DoctorAvailabilitySerializer,
)
from accounts.permissions import IsAdmin, IsAdminOrReadOnly, IsDoctorOrAdmin


class HospitalViewSet(viewsets.ModelViewSet):
    """
    CRUD for hospitals.
    - GET: Public access (list & detail)
    - POST/PUT/DELETE: Admin only
    """
    queryset = Hospital.objects.filter(is_active=True)
    serializer_class = HospitalSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ['city', 'state', 'hospital_type', 'is_active']
    search_fields = ['name', 'city', 'state']
    ordering_fields = ['name', 'city', 'created_at']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [AllowAny()]
        return [IsAuthenticated(), IsAdmin()]


class DepartmentViewSet(viewsets.ModelViewSet):
    """
    CRUD for departments within hospitals.
    - GET: Public access
    - POST/PUT/DELETE: Admin only
    """
    queryset = Department.objects.filter(is_active=True).select_related('hospital')
    serializer_class = DepartmentSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ['hospital', 'is_active']
    search_fields = ['name']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [AllowAny()]
        return [IsAuthenticated(), IsAdmin()]


class DoctorProfileViewSet(viewsets.ModelViewSet):
    """
    View and manage doctor profiles.
    - GET: Public access (search/filter doctors)
    - POST/PUT/DELETE: Admin only
    - Doctors can update their own profile via /me/ action
    """
    queryset = (
        DoctorProfile.objects
        .filter(is_available=True)
        .select_related('user', 'hospital', 'department')
        .prefetch_related('availability_slots')
    )
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = [
        'hospital', 'department', 'specialization', 'is_available',
    ]
    search_fields = [
        'user__first_name', 'user__last_name', 'specialization',
        'qualification',
    ]
    ordering_fields = ['user__last_name', 'experience_years', 'consultation_fee']

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return DoctorProfileCreateUpdateSerializer
        return DoctorProfileSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [AllowAny()]
        return [IsAuthenticated(), IsDoctorOrAdmin()]

    @action(detail=False, methods=['get', 'put', 'patch'], permission_classes=[IsAuthenticated])
    def me(self, request):
        """Get or update the current doctor's own profile."""
        try:
            profile = DoctorProfile.objects.get(user=request.user)
        except DoctorProfile.DoesNotExist:
            return Response(
                {'detail': 'Doctor profile not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if request.method == 'GET':
            serializer = DoctorProfileSerializer(profile)
            return Response(serializer.data)

        serializer = DoctorProfileCreateUpdateSerializer(
            profile, data=request.data, partial=request.method == 'PATCH'
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class DoctorAvailabilityViewSet(viewsets.ModelViewSet):
    """
    Manage doctor availability slots.
    - GET: Public (view available slots)
    - POST/PUT/DELETE: Doctor (own) or Admin
    """
    queryset = DoctorAvailability.objects.filter(is_active=True).select_related('doctor__user')
    serializer_class = DoctorAvailabilitySerializer
    filterset_fields = ['doctor', 'day_of_week', 'is_active']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [AllowAny()]
        return [IsAuthenticated(), IsDoctorOrAdmin()]

    def get_queryset(self):
        qs = super().get_queryset()
        doctor_id = self.request.query_params.get('doctor_id')
        if doctor_id:
            qs = qs.filter(doctor_id=doctor_id)
        return qs
