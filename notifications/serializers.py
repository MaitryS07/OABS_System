"""
Serializers for the notifications app.
"""
from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for user notifications."""

    class Meta:
        model = Notification
        fields = [
            'id', 'notification_type', 'title', 'message', 'is_read',
            'channel', 'sent_at', 'read_at', 'related_object_type',
            'related_object_id',
        ]
        read_only_fields = [
            'id', 'notification_type', 'title', 'message', 'channel',
            'sent_at', 'related_object_type', 'related_object_id',
        ]
