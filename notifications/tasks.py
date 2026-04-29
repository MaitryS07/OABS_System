"""
Celery tasks for sending email and SMS notifications.
"""
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings


@shared_task(bind=True, max_retries=3)
def send_email_notification(self, recipient_email, subject, message):
    """Send an email notification."""
    try:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [recipient_email],
            fail_silently=False,
        )
    except Exception as exc:
        self.retry(exc=exc, countdown=60)


@shared_task(bind=True, max_retries=3)
def send_sms_notification(self, phone_number, message):
    """
    Send an SMS notification.
    Placeholder implementation — integrate with an SMS gateway
    (e.g. Twilio, MSG91) in production.
    """
    try:
        # TODO: Replace with actual SMS gateway integration
        print(f"[SMS] To: {phone_number} | Message: {message}")
    except Exception as exc:
        self.retry(exc=exc, countdown=60)


@shared_task
def send_bulk_notifications(notification_ids):
    """Process a batch of notification IDs and send them."""
    from .models import Notification

    notifications = Notification.objects.filter(
        id__in=notification_ids, is_read=False
    ).select_related('recipient')

    for notif in notifications:
        if notif.channel == 'EMAIL':
            send_email_notification.delay(
                notif.recipient.email, notif.title, notif.message
            )
        elif notif.channel == 'SMS' and notif.recipient.phone:
            send_sms_notification.delay(
                notif.recipient.phone, notif.message
            )
