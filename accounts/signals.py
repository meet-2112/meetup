"""Accounts signals — creates DiscoveryPreference for new users."""

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_discovery_preference(sender, instance, created, **kwargs):
    if created:
        from discovery.models import DiscoveryPreference
        DiscoveryPreference.objects.get_or_create(user=instance)
