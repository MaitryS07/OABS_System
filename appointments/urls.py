"""
URL patterns for the appointments app.
Mounted at: /api/v1/
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AppointmentViewSet, AvailableSlotsView

router = DefaultRouter()
router.register(r'appointments', AppointmentViewSet, basename='appointments')

urlpatterns = [
    path('', include(router.urls)),
    path(
        'appointments/doctor/<int:doctor_id>/slots/',
        AvailableSlotsView.as_view(),
        name='available-slots',
    ),
]
