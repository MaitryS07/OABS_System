"""
API views for appointment booking, management, and reporting.
"""
from datetime import datetime, timedelta, time

from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.db.models import Count, Q
from django.utils import timezone

from .models import Appointment, AppointmentStatusLog
from .serializers import (
    AppointmentCreateSerializer,
    AppointmentDetailSerializer,
    AppointmentStatusUpdateSerializer,
    AppointmentCancelSerializer,
    AppointmentRescheduleSerializer,
    AvailableSlotSerializer,
    AppointmentReportSerializer,
)
from hospitals.models import DoctorProfile, DoctorAvailability
from accounts.permissions import (
    IsAdmin,
    IsPatient,
    IsDoctorOrAdmin,
    IsOwnerOrAdmin,
)


class AppointmentViewSet(viewsets.ModelViewSet):
    """
    Full appointment lifecycle management.

    Patients: Book, view own, cancel, reschedule.
    Doctors: View assigned, update status.
    Admins: Full access + reports.
    """
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status', 'date', 'doctor', 'hospital']
    search_fields = ['booking_reference', 'patient__first_name', 'patient__last_name']
    ordering_fields = ['date', 'time_slot_start', 'created_at']

    def get_serializer_class(self):
        if self.action == 'create':
            return AppointmentCreateSerializer
        return AppointmentDetailSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Appointment.objects.select_related(
            'patient', 'doctor__user', 'hospital'
        ).prefetch_related('status_logs')

        if user.role == 'ADMIN':
            return qs
        elif user.role == 'DOCTOR':
            return qs.filter(doctor__user=user)
        else:
            return qs.filter(patient=user)

    def perform_create(self, serializer):
        appointment = serializer.save()
        # Create initial status log
        AppointmentStatusLog.objects.create(
            appointment=appointment,
            old_status='',
            new_status=Appointment.Status.PENDING,
            changed_by=self.request.user,
            remarks='Appointment booked',
        )
        # Trigger confirmation notification (Celery)
        try:
            from .tasks import send_appointment_confirmation
            send_appointment_confirmation.delay(appointment.id)
        except ImportError:
            pass

    # ── Custom Actions ──────────────────────────────────────────────────

    @action(detail=False, methods=['get'], url_path='my')
    def my_appointments(self, request):
        """Get current user's appointments (patients & doctors)."""
        qs = self.get_queryset()
        status_filter = request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)

        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = AppointmentDetailSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = AppointmentDetailSerializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel(self, request, pk=None):
        """Cancel an appointment with a reason."""
        appointment = self.get_object()

        # Only patient or admin can cancel
        if request.user != appointment.patient and request.user.role != 'ADMIN':
            return Response(
                {'detail': 'Only the patient or admin can cancel.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        if appointment.status in ('COMPLETED', 'CANCELLED', 'NO_SHOW'):
            return Response(
                {'detail': f'Cannot cancel an appointment with status "{appointment.status}".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AppointmentCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        old_status = appointment.status
        appointment.status = Appointment.Status.CANCELLED
        appointment.cancellation_reason = serializer.validated_data['cancellation_reason']
        appointment.save()

        AppointmentStatusLog.objects.create(
            appointment=appointment,
            old_status=old_status,
            new_status=Appointment.Status.CANCELLED,
            changed_by=request.user,
            remarks=serializer.validated_data['cancellation_reason'],
        )

        # Notify
        try:
            from .tasks import send_cancellation_notification
            send_cancellation_notification.delay(appointment.id)
        except ImportError:
            pass

        return Response(
            {'detail': 'Appointment cancelled successfully.'},
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=['post'], url_path='reschedule')
    def reschedule(self, request, pk=None):
        """Reschedule an appointment to a new date/time."""
        old_appointment = self.get_object()

        if request.user != old_appointment.patient and request.user.role != 'ADMIN':
            return Response(
                {'detail': 'Only the patient or admin can reschedule.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        if old_appointment.status in ('COMPLETED', 'CANCELLED', 'NO_SHOW', 'RESCHEDULED'):
            return Response(
                {'detail': f'Cannot reschedule appointment with status "{old_appointment.status}".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AppointmentRescheduleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Create new appointment
        new_appointment_data = {
            'doctor': old_appointment.doctor.id,
            'hospital': old_appointment.hospital.id,
            'date': serializer.validated_data['new_date'],
            'time_slot_start': serializer.validated_data['new_time_slot_start'],
            'time_slot_end': serializer.validated_data['new_time_slot_end'],
            'reason': old_appointment.reason,
            'notes': serializer.validated_data.get('reason', ''),
        }
        create_serializer = AppointmentCreateSerializer(
            data=new_appointment_data, context={'request': request}
        )
        create_serializer.is_valid(raise_exception=True)
        new_appointment = create_serializer.save(rescheduled_from=old_appointment)

        # Mark old appointment as rescheduled
        old_status = old_appointment.status
        old_appointment.status = Appointment.Status.RESCHEDULED
        old_appointment.save()

        AppointmentStatusLog.objects.create(
            appointment=old_appointment,
            old_status=old_status,
            new_status=Appointment.Status.RESCHEDULED,
            changed_by=request.user,
            remarks=f'Rescheduled to {new_appointment.booking_reference}',
        )

        return Response(
            AppointmentDetailSerializer(new_appointment).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['patch'], url_path='status')
    def update_status(self, request, pk=None):
        """Update appointment status (doctor/admin only)."""
        appointment = self.get_object()

        if request.user.role not in ('DOCTOR', 'ADMIN'):
            return Response(
                {'detail': 'Only doctors and admins can update status.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = AppointmentStatusUpdateSerializer(
            data=request.data, context={'appointment': appointment}
        )
        serializer.is_valid(raise_exception=True)

        old_status = appointment.status
        new_status = serializer.validated_data['status']
        appointment.status = new_status

        if serializer.validated_data.get('doctor_notes'):
            appointment.doctor_notes = serializer.validated_data['doctor_notes']

        appointment.save()

        AppointmentStatusLog.objects.create(
            appointment=appointment,
            old_status=old_status,
            new_status=new_status,
            changed_by=request.user,
            remarks=serializer.validated_data.get('remarks', ''),
        )

        return Response(
            AppointmentDetailSerializer(appointment).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=['get'], url_path='reports',
            permission_classes=[IsAuthenticated, IsAdmin])
    def reports(self, request):
        """Generate appointment analytics for admin dashboard."""
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now().date() - timedelta(days=days)
        end_date = timezone.now().date()

        qs = Appointment.objects.filter(date__gte=start_date, date__lte=end_date)
        data = {
            'total_appointments': qs.count(),
            'pending': qs.filter(status=Appointment.Status.PENDING).count(),
            'confirmed': qs.filter(status=Appointment.Status.CONFIRMED).count(),
            'completed': qs.filter(status=Appointment.Status.COMPLETED).count(),
            'cancelled': qs.filter(status=Appointment.Status.CANCELLED).count(),
            'no_show': qs.filter(status=Appointment.Status.NO_SHOW).count(),
            'date_range_start': start_date,
            'date_range_end': end_date,
        }
        return Response(AppointmentReportSerializer(data).data)


class AvailableSlotsView(generics.GenericAPIView):
    """
    Get available appointment slots for a doctor on a specific date.
    Public endpoint: GET /api/v1/appointments/doctor/<doctor_id>/slots/?date=YYYY-MM-DD
    """
    permission_classes = [AllowAny]
    serializer_class = AvailableSlotSerializer

    def get(self, request, doctor_id):
        date_str = request.query_params.get('date')
        if not date_str:
            return Response(
                {'detail': 'Query parameter "date" is required (YYYY-MM-DD).'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'detail': 'Invalid date format. Use YYYY-MM-DD.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            doctor = DoctorProfile.objects.get(id=doctor_id)
        except DoctorProfile.DoesNotExist:
            return Response(
                {'detail': 'Doctor not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        day_of_week = date.weekday()
        availabilities = DoctorAvailability.objects.filter(
            doctor=doctor, day_of_week=day_of_week, is_active=True
        )

        # Build available slots
        slots = []
        for avail in availabilities:
            current_start = datetime.combine(date, avail.start_time)
            end_boundary = datetime.combine(date, avail.end_time)
            slot_duration = timedelta(minutes=avail.slot_duration_minutes)

            while current_start + slot_duration <= end_boundary:
                slot_end = current_start + slot_duration
                # Count existing bookings for this slot
                booked_count = Appointment.objects.filter(
                    doctor=doctor,
                    date=date,
                    time_slot_start=current_start.time(),
                    status__in=[
                        Appointment.Status.PENDING,
                        Appointment.Status.CONFIRMED,
                        Appointment.Status.IN_PROGRESS,
                    ],
                ).count()

                available_spots = avail.max_patients_per_slot - booked_count
                if available_spots > 0:
                    slots.append({
                        'time_start': current_start.time(),
                        'time_end': slot_end.time(),
                        'available_spots': available_spots,
                    })

                current_start += slot_duration

        serializer = AvailableSlotSerializer(slots, many=True)
        return Response(serializer.data)
