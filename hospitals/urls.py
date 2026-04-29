"""
URL patterns for the hospitals app.
Mounted at: /api/v1/
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    HospitalViewSet,
    DepartmentViewSet,
    DoctorProfileViewSet,
    DoctorAvailabilityViewSet,
)

router = DefaultRouter()
router.register(r'hospitals', HospitalViewSet, basename='hospitals')
router.register(r'departments', DepartmentViewSet, basename='departments')
router.register(r'doctors', DoctorProfileViewSet, basename='doctors')
router.register(r'doctor-availability', DoctorAvailabilityViewSet, basename='doctor-availability')

urlpatterns = [
    path('', include(router.urls)),
]
