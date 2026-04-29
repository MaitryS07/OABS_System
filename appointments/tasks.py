"""
Celery tasks for appointment notifications (email/SMS reminders).
"""
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings


@shared_task(bind=True, max_retries=3)
def send_appointment_confirmation(self, appointment_id):
    """Send booking confirmation email/SMS to the patient."""
    try:
        from .models import Appointment
        appointment = Appointment.objects.select_related(
            'patient', 'doctor__user', 'hospital'
        ).get(id=appointment_id)

        subject = f'Appointment Confirmed — {appointment.booking_reference}'
        message = (
            f"Dear {appointment.patient.full_name},\n\n"
            f"Your appointment has been booked successfully.\n\n"
            f"Booking Reference: {appointment.booking_reference}\n"
            f"Doctor: Dr. {appointment.doctor.user.full_name}\n"
            f"Hospital: {appointment.hospital.name}\n"
            f"Date: {appointment.date}\n"
            f"Time: {appointment.time_slot_start} — {appointment.time_slot_end}\n\n"
            f"Please arrive 15 minutes before your scheduled time.\n\n"
            f"— OABS Government Hospital System"
        )

        send_mail(
            subject, message,
            settings.DEFAULT_FROM_EMAIL,
            [appointment.patient.email],
            fail_silently=False,
        )

        # Log notification
        from notifications.models import Notification
        Notification.objects.create(
            recipient=appointment.patient,
            notification_type=Notification.NotificationType.BOOKING_CONFIRMED,
            title=subject,
            message=message,
            channel=Notification.Channel.EMAIL,
            related_object_type='appointment',
            related_object_id=appointment.id,
        )

    except Exception as exc:
        self.retry(exc=exc, countdown=60)


@shared_task(bind=True, max_retries=3)
def send_appointment_reminder(self, appointment_id):
    """Send a reminder email/SMS before the appointment."""
    try:
        from .models import Appointment
        appointment = Appointment.objects.select_related(
            'patient', 'doctor__user', 'hospital'
        ).get(id=appointment_id)

        if appointment.status in ('CANCELLED', 'COMPLETED', 'NO_SHOW', 'RESCHEDULED'):
            return

        subject = f'Appointment Reminder — {appointment.booking_reference}'
        message = (
            f"Dear {appointment.patient.full_name},\n\n"
            f"This is a reminder for your upcoming appointment.\n\n"
            f"Booking Reference: {appointment.booking_reference}\n"
            f"Doctor: Dr. {appointment.doctor.user.full_name}\n"
            f"Date: {appointment.date}\n"
            f"Time: {appointment.time_slot_start}\n\n"
            f"— OABS Government Hospital System"
        )

        send_mail(
            subject, message,
            settings.DEFAULT_FROM_EMAIL,
            [appointment.patient.email],
            fail_silently=False,
        )

        from notifications.models import Notification
        Notification.objects.create(
            recipient=appointment.patient,
            notification_type=Notification.NotificationType.APPOINTMENT_REMINDER,
            title=subject,
            message=message,
            channel=Notification.Channel.EMAIL,
            related_object_type='appointment',
            related_object_id=appointment.id,
        )

    except Exception as exc:
        self.retry(exc=exc, countdown=60)


@shared_task(bind=True, max_retries=3)
def send_cancellation_notification(self, appointment_id):
    """Notify patient about appointment cancellation."""
    try:
        from .models import Appointment
        appointment = Appointment.objects.select_related(
            'patient', 'doctor__user', 'hospital'
        ).get(id=appointment_id)

        subject = f'Appointment Cancelled — {appointment.booking_reference}'
        message = (
            f"Dear {appointment.patient.full_name},\n\n"
            f"Your appointment ({appointment.booking_reference}) has been cancelled.\n"
            f"Reason: {appointment.cancellation_reason}\n\n"
            f"You may book a new appointment at your convenience.\n\n"
            f"— OABS Government Hospital System"
        )

        send_mail(
            subject, message,
            settings.DEFAULT_FROM_EMAIL,
            [appointment.patient.email],
            fail_silently=False,
        )

        from notifications.models import Notification
        Notification.objects.create(
            recipient=appointment.patient,
            notification_type=Notification.NotificationType.CANCELLED,
            title=subject,
            message=message,
            channel=Notification.Channel.EMAIL,
            related_object_type='appointment',
            related_object_id=appointment.id,
        )

    except Exception as exc:
        self.retry(exc=exc, countdown=60)
