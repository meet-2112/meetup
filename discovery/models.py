"""Discovery app models for nearby user detection."""

from django.db import models
from django.conf import settings
from django.utils import timezone


class DiscoveryPreference(models.Model):
    """User's nearby discovery opt-in preference."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='discovery_preference'
    )
    is_enabled = models.BooleanField(default=False)
    radius_meters = models.IntegerField(default=5000)
    show_to_others = models.BooleanField(default=True)
    allow_connection_requests = models.BooleanField(default=True)
    last_location_lat = models.FloatField(null=True, blank=True)
    last_location_lng = models.FloatField(null=True, blank=True)
    last_location_updated = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'discovery_preference'

    def __str__(self):
        status = 'enabled' if self.is_enabled else 'disabled'
        return f'Discovery for {self.user.username}: {status}'

    def update_location(self, lat, lng):
        """Update user's last known location."""
        self.last_location_lat = lat
        self.last_location_lng = lng
        self.last_location_updated = timezone.now()
        self.save(update_fields=['last_location_lat', 'last_location_lng', 'last_location_updated'])

    def has_stale_location(self, minutes=30):
        """Check if location data is older than `minutes`."""
        if not self.last_location_updated:
            return True
        delta = timezone.now() - self.last_location_updated
        return delta.total_seconds() > minutes * 60


class Encounter(models.Model):
    """Record of two users detected nearby each other."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('user1_accepted', 'User 1 Accepted'),
        ('user2_accepted', 'User 2 Accepted'),
        ('both_accepted', 'Both Accepted'),
        ('declined', 'Declined'),
        ('expired', 'Expired'),
    ]

    user1 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='encounters_as_user1'
    )
    user2 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='encounters_as_user2'
    )
    estimated_distance_meters = models.FloatField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    user1_accepted = models.BooleanField(default=False)
    user2_accepted = models.BooleanField(default=False)
    notification_sent = models.BooleanField(default=False)
    encounter_lat = models.FloatField(null=True, blank=True)
    encounter_lng = models.FloatField(null=True, blank=True)
    conversation = models.ForeignKey(
        'chat.Conversation',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='encounter'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = 'discovery_encounter'
        ordering = ['-created_at']

    def __str__(self):
        return f'Encounter: {self.user1} & {self.user2} ({self.status})'

    def is_participant(self, user):
        return user == self.user1 or user == self.user2

    def get_other_user(self, user):
        return self.user2 if user == self.user1 else self.user1

    def accept(self, user):
        """Record a user's acceptance of the encounter."""
        if user == self.user1:
            self.user1_accepted = True
            self.status = 'user1_accepted'
        elif user == self.user2:
            self.user2_accepted = True
            self.status = 'user2_accepted'
        if self.user1_accepted and self.user2_accepted:
            self.status = 'both_accepted'
        self.save()
        return self.status == 'both_accepted'

    def decline(self):
        self.status = 'declined'
        self.save(update_fields=['status'])

    def is_mutual_acceptance(self):
        return self.user1_accepted and self.user2_accepted

    def is_expired(self):
        from django.utils import timezone
        return timezone.now() > self.expires_at


class ConnectionRequest(models.Model):
    """Connection request between two users from an encounter."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('declined', 'Declined'),
    ]

    from_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='connection_requests_sent'
    )
    to_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='connection_requests_received'
    )
    encounter = models.ForeignKey(
        Encounter,
        on_delete=models.CASCADE,
        related_name='connection_requests',
        null=True,
        blank=True
    )
    message = models.TextField(blank=True, max_length=500)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'discovery_connection_request'
        unique_together = ('from_user', 'to_user', 'encounter')

    def __str__(self):
        return f'ConnectionRequest: {self.from_user} -> {self.to_user} ({self.status})'
