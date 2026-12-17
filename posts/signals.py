"""Posts signals — creates notifications on likes and comments."""

from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender='posts.Like')
def notify_on_like(sender, instance, created, **kwargs):
    if created and instance.user != instance.post.author:
        from notifications.utils import create_notification
        create_notification(
            recipient=instance.post.author,
            sender=instance.user,
            notification_type='like',
            title=f'{instance.user.get_display_name()} liked your post',
            message=f'{instance.user.get_display_name()} liked your post.',
            url=f'/posts/{instance.post.pk}/',
            related_post_id=instance.post.pk,
        )


@receiver(post_save, sender='posts.Comment')
def notify_on_comment(sender, instance, created, **kwargs):
    if created and instance.author != instance.post.author:
        from notifications.utils import create_notification
        create_notification(
            recipient=instance.post.author,
            sender=instance.author,
            notification_type='comment',
            title=f'{instance.author.get_display_name()} commented on your post',
            message=instance.text[:100],
            url=f'/posts/{instance.post.pk}/',
            related_post_id=instance.post.pk,
        )
