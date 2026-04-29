"""
Model for the universal notification system.
"""
from django.db import models
from django.conf import settings


class Notification(models.Model):
    """
    Universal notification log. Tracks all notifications sent to users
    across email, SMS, and in-app channels.
    """

    class NotificationType(models.TextChoices):
        APPOINTMENT_REMINDER = 'APPOINTMENT_REMINDER', 'Appointment Reminder'
        BOOKING_CONFIRMED = 'BOOKING_CONFIRMED', 'Booking Confirmed'
        CANCELLED = 'CANCELLED', 'Appointment Cancelled'
        RESCHEDULED = 'RESCHEDULED', 'Appointment Rescheduled'
        PRESCRIPTION_READY = 'PRESCRIPTION_READY', 'Prescription Ready'
        MEDICINE_DISPENSED = 'MEDICINE_DISPENSED', 'Medicine Dispensed'
        STOCK_LOW = 'STOCK_LOW', 'Low Stock Alert'
        GENERAL = 'GENERAL', 'General'

    class Channel(models.TextChoices):
        EMAIL = 'EMAIL', 'Email'
        SMS = 'SMS', 'SMS'
        IN_APP = 'IN_APP', 'In-App'

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    notification_type = models.CharField(
        max_length=30, choices=NotificationType.choices, default=NotificationType.GENERAL
    )
    title = models.CharField(max_length=255)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    channel = models.CharField(
        max_length=10, choices=Channel.choices, default=Channel.IN_APP
    )
    sent_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    related_object_type = models.CharField(max_length=50, blank=True)
    related_object_id = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        db_table = 'notifications'
        ordering = ['-sent_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
        ]

    def __str__(self):
        return f"{self.title} → {self.recipient.email}"
