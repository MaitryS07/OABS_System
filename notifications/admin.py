"""Django admin configuration for the notifications app."""
from django.contrib import admin
from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        'recipient', 'notification_type', 'title',
        'channel', 'is_read', 'sent_at',
    )
    list_filter = ('notification_type', 'channel', 'is_read')
    search_fields = ('title', 'recipient__email')
    readonly_fields = ('sent_at',)
