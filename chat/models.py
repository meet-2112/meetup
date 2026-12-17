"""Chat app models."""

from django.db import models
from django.conf import settings
from django.utils import timezone


class Conversation(models.Model):
    """A private 1-to-1 conversation between two users."""
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='conversations'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'chat_conversation'
        ordering = ['-updated_at']

    def __str__(self):
        participants = self.participants.all()
        return f'Conversation: {" & ".join(str(p) for p in participants)}'

    def get_other_participant(self, user):
        return self.participants.exclude(pk=user.pk).first()

    def get_last_message(self):
        return self.messages.order_by('-created_at').first()

    def get_unread_count(self, user):
        return self.messages.filter(is_read=False).exclude(sender=user).count()

    @classmethod
    def get_or_create_conversation(cls, user1, user2):
        """Get existing 1-to-1 conversation or create a new one."""
        convs = cls.objects.filter(participants=user1).filter(participants=user2)
        for conv in convs:
            if conv.participants.count() == 2:
                return conv, False
        conv = cls.objects.create()
        conv.participants.add(user1, user2)
        return conv, True


class Message(models.Model):
    """A message in a conversation."""
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages'
    )
    content = models.TextField(max_length=4000)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'chat_message'
        ordering = ['created_at']

    def __str__(self):
        return f'Message from {self.sender} in conv {self.conversation.pk}'

    def mark_as_read(self):
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
