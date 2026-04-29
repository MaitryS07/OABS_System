"""
Serializers for Appointment booking, status updates, rescheduling, and reports.
"""
from datetime import datetime, timedelta

from rest_framework import serializers
from django.db.models import Count, Q
from django.utils import timezone

from .models import Appointment, AppointmentStatusLog
from hospitals.models import DoctorProfile, DoctorAvailability


class AppointmentStatusLogSerializer(serializers.ModelSerializer):
    """Serializer for appointment status audit trail."""

    changed_by_name = serializers.CharField(
        source='changed_by.full_name', read_only=True, default=None
    )

    class Meta:
        model = AppointmentStatusLog
        fields = [
            'id', 'old_status', 'new_status', 'changed_by',
            'changed_by_name', 'remarks', 'timestamp',
        ]
        read_only_fields = ['id', 'timestamp']


class AppointmentCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for booking an appointment.
    Validates date/time against doctor availability and existing bookings.
    """

    class Meta:
        model = Appointment
        fields = [
            'id', 'doctor', 'hospital', 'date', 'time_slot_start',
            'time_slot_end', 'reason', 'notes', 'booking_reference',
        ]
        read_only_fields = ['id', 'booking_reference']

    def validate(self, attrs):
        doctor = attrs['doctor']
        date = attrs['date']
        start_time = attrs['time_slot_start']
        end_time = attrs['time_slot_end']

        # Ensure date is in the future
        if date < timezone.now().date():
            raise serializers.ValidationError(
                {'date': 'Cannot book appointments in the past.'}
            )

        # Check doctor belongs to the specified hospital
        if doctor.hospital_id != attrs['hospital'].id:
            raise serializers.ValidationError(
                {'hospital': 'Selected doctor does not belong to this hospital.'}
            )

        # Check doctor availability for the given day
        day_of_week = date.weekday()
        availability = DoctorAvailability.objects.filter(
            doctor=doctor,
            day_of_week=day_of_week,
            start_time__lte=start_time,
            end_time__gte=end_time,
            is_active=True,
        )
        if not availability.exists():
            raise serializers.ValidationError(
                {'time_slot_start': 'Doctor is not available at this time slot.'}
            )

        # Check for conflicting appointments
        conflicts = Appointment.objects.filter(
            doctor=doctor,
            date=date,
            time_slot_start=start_time,
            status__in=[
                Appointment.Status.PENDING,
                Appointment.Status.CONFIRMED,
                Appointment.Status.IN_PROGRESS,
            ],
        )
        avail_slot = availability.first()
        if conflicts.count() >= avail_slot.max_patients_per_slot:
            raise serializers.ValidationError(
                {'time_slot_start': 'This time slot is fully booked.'}
            )

        return attrs

    def create(self, validated_data):
        validated_data['patient'] = self.context['request'].user
        return super().create(validated_data)


class AppointmentDetailSerializer(serializers.ModelSerializer):
    """Detailed appointment view with nested patient, doctor, hospital info."""

    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    patient_email = serializers.EmailField(source='patient.email', read_only=True)
    patient_phone = serializers.CharField(source='patient.phone', read_only=True)
    doctor_name = serializers.SerializerMethodField()
    doctor_specialization = serializers.CharField(
        source='doctor.specialization', read_only=True
    )
    hospital_name = serializers.CharField(source='hospital.name', read_only=True)
    status_logs = AppointmentStatusLogSerializer(many=True, read_only=True)

    class Meta:
        model = Appointment
        fields = [
            'id', 'booking_reference', 'patient', 'patient_name',
            'patient_email', 'patient_phone', 'doctor', 'doctor_name',
            'doctor_specialization', 'hospital', 'hospital_name',
            'date', 'time_slot_start', 'time_slot_end', 'status',
            'reason', 'notes', 'doctor_notes', 'cancellation_reason',
            'rescheduled_from', 'status_logs',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'booking_reference', 'created_at', 'updated_at']

    def get_doctor_name(self, obj):
        return f"Dr. {obj.doctor.user.full_name}"


class AppointmentStatusUpdateSerializer(serializers.Serializer):
    """Serializer for doctors/admins to update appointment status."""

    status = serializers.ChoiceField(choices=Appointment.Status.choices)
    remarks = serializers.CharField(required=False, allow_blank=True, default='')
    doctor_notes = serializers.CharField(required=False, allow_blank=True, default='')

    def validate_status(self, value):
        appointment = self.context['appointment']
        # Define valid status transitions
        valid_transitions = {
            'PENDING': ['CONFIRMED', 'CANCELLED'],
            'CONFIRMED': ['IN_PROGRESS', 'CANCELLED', 'NO_SHOW'],
            'IN_PROGRESS': ['COMPLETED', 'CANCELLED'],
            'COMPLETED': [],
            'CANCELLED': [],
            'NO_SHOW': [],
            'RESCHEDULED': [],
        }
        allowed = valid_transitions.get(appointment.status, [])
        if value not in allowed:
            raise serializers.ValidationError(
                f"Cannot transition from '{appointment.status}' to '{value}'. "
                f"Allowed: {allowed}"
            )
        return value


class AppointmentCancelSerializer(serializers.Serializer):
    """Serializer for cancelling an appointment."""

    cancellation_reason = serializers.CharField(required=True, min_length=10)


class AppointmentRescheduleSerializer(serializers.Serializer):
    """Serializer for rescheduling an appointment to a new date/time."""

    new_date = serializers.DateField()
    new_time_slot_start = serializers.TimeField()
    new_time_slot_end = serializers.TimeField()
    reason = serializers.CharField(required=False, default='')

    def validate_new_date(self, value):
        if value < timezone.now().date():
            raise serializers.ValidationError('Cannot reschedule to a past date.')
        return value


class AvailableSlotSerializer(serializers.Serializer):
    """Serializer for available appointment slots response."""

    time_start = serializers.TimeField()
    time_end = serializers.TimeField()
    available_spots = serializers.IntegerField()


class AppointmentReportSerializer(serializers.Serializer):
    """Serializer for admin appointment analytics."""

    total_appointments = serializers.IntegerField()
    pending = serializers.IntegerField()
    confirmed = serializers.IntegerField()
    completed = serializers.IntegerField()
    cancelled = serializers.IntegerField()
    no_show = serializers.IntegerField()
    date_range_start = serializers.DateField()
    date_range_end = serializers.DateField()
