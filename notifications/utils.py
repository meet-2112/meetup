"""Notification utility functions."""

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def create_notification(recipient, notification_type, title, message,
                        sender=None, url='', related_post_id=None,
                        related_encounter_id=None):
    """Create and push a real-time notification."""
    from .models import Notification
    notif = Notification.objects.create(
        recipient=recipient,
        sender=sender,
        notification_type=notification_type,
        title=title,
        message=message,
        url=url,
        related_post_id=related_post_id,
        related_encounter_id=related_encounter_id,
    )
    # Push via WebSocket
    channel_layer = get_channel_layer()
    if channel_layer:
        try:
            async_to_sync(channel_layer.group_send)(
                f'notifications_{recipient.pk}',
                {
                    'type': 'notification_message',
                    'id': notif.pk,
                    'notification_type': notification_type,
                    'title': title,
                    'message': message,
                    'url': url,
                    'timestamp': notif.created_at.strftime('%b %d, %H:%M'),
                }
            )
        except Exception:
            pass
    return notif
