"""
Models for Appointment management with status tracking and audit log.
"""
from django.db import models
from django.conf import settings


class Appointment(models.Model):
    """
    Core appointment entity linking a patient to a doctor at a specific
    date/time slot. Tracks full lifecycle from booking through completion.
    """

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'
        NO_SHOW = 'NO_SHOW', 'No Show'
        RESCHEDULED = 'RESCHEDULED', 'Rescheduled'

    # ── Relationships ───────────────────────────────────────────────────
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='patient_appointments',
        limit_choices_to={'role': 'PATIENT'},
    )
    doctor = models.ForeignKey(
        'hospitals.DoctorProfile',
        on_delete=models.CASCADE,
        related_name='appointments',
    )
    hospital = models.ForeignKey(
        'hospitals.Hospital',
        on_delete=models.CASCADE,
        related_name='appointments',
    )

    # ── Schedule ────────────────────────────────────────────────────────
    date = models.DateField(db_index=True)
    time_slot_start = models.TimeField()
    time_slot_end = models.TimeField()

    # ── Status ──────────────────────────────────────────────────────────
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    reason = models.TextField(help_text='Reason for the appointment')
    notes = models.TextField(blank=True, help_text='Additional notes from patient')
    doctor_notes = models.TextField(blank=True, help_text='Notes from the doctor')
    cancellation_reason = models.TextField(blank=True)
    rescheduled_from = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='rescheduled_to',
    )

    # ── Metadata ────────────────────────────────────────────────────────
    booking_reference = models.CharField(max_length=20, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'appointments'
        ordering = ['-date', '-time_slot_start']
        indexes = [
            models.Index(fields=['doctor', 'date']),
            models.Index(fields=['patient', 'status']),
        ]

    def __str__(self):
        return (
            f"Appt #{self.booking_reference} — "
            f"{self.patient.full_name} with Dr. {self.doctor.user.full_name} "
            f"on {self.date}"
        )

    def save(self, *args, **kwargs):
        if not self.booking_reference:
            self.booking_reference = self._generate_reference()
        super().save(*args, **kwargs)

    def _generate_reference(self):
        """Generate a unique booking reference like OABS-20260426-0001."""
        import uuid
        date_str = self.date.strftime('%Y%m%d') if self.date else '00000000'
        short_uuid = uuid.uuid4().hex[:6].upper()
        return f"OABS-{date_str}-{short_uuid}"


class AppointmentStatusLog(models.Model):
    """Audit trail for appointment status changes."""

    appointment = models.ForeignKey(
        Appointment, on_delete=models.CASCADE, related_name='status_logs'
    )
    old_status = models.CharField(max_length=20, choices=Appointment.Status.choices)
    new_status = models.CharField(max_length=20, choices=Appointment.Status.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='status_changes',
    )
    remarks = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'appointment_status_logs'
        ordering = ['-timestamp']

    def __str__(self):
        return (
            f"Appt #{self.appointment.booking_reference}: "
            f"{self.old_status} → {self.new_status}"
        )
