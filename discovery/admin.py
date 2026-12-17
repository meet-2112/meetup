from django.contrib import admin
from .models import DiscoveryPreference, Encounter, ConnectionRequest


@admin.register(DiscoveryPreference)
class DiscoveryPreferenceAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_enabled', 'radius_meters', 'last_location_updated')
    list_filter = ('is_enabled',)


@admin.register(Encounter)
class EncounterAdmin(admin.ModelAdmin):
    list_display = ('user1', 'user2', 'estimated_distance_meters', 'status', 'created_at')
    list_filter = ('status',)


@admin.register(ConnectionRequest)
class ConnectionRequestAdmin(admin.ModelAdmin):
    list_display = ('from_user', 'to_user', 'status', 'created_at')
    list_filter = ('status',)
