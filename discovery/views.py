"""Discovery views — nearby user detection and real-time proximity discovery."""

import math
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.conf import settings
from django.db.models import Q

from .models import DiscoveryPreference, Encounter, ConnectionRequest
from accounts.models import User, BlockedUser


def haversine_distance(lat1, lng1, lat2, lng2):
    """
    Calculate great-circle distance in meters between two GPS coordinates
    using the Haversine formula.
    """
    R = 6371000  # Earth's radius in meters
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def get_nearby_users(current_user, lat, lng, radius_meters=5000):
    """
    Find opted-in users within radius_meters of the provided coordinates.
    Strictly excludes:
    - The current user
    - Users who have not enabled discovery (is_enabled=False)
    - Users who have hidden themselves (show_to_others=False)
    - Users who have not shared location (lat/lng is None)
    - Blocked users (in either direction)
    """
    # Exclude users with block relationships
    blocked_ids = set(
        BlockedUser.objects.filter(blocker=current_user).values_list('blocked_id', flat=True)
    ).union(
        BlockedUser.objects.filter(blocked=current_user).values_list('blocker_id', flat=True)
    )

    candidates = DiscoveryPreference.objects.filter(
        is_enabled=True,
        show_to_others=True,
        last_location_lat__isnull=False,
        last_location_lng__isnull=False,
    ).exclude(
        user=current_user
    ).exclude(
        user_id__in=blocked_ids
    ).select_related('user')

    results = []
    for pref in candidates:
        dist = haversine_distance(lat, lng, pref.last_location_lat, pref.last_location_lng)
        if dist <= radius_meters:
            formatted_dist = f"{int(round(dist))} m" if dist < 1000 else f"{dist / 1000:.1f} km"
            results.append({
                'preference': pref,
                'user': pref.user,
                'distance_meters': round(dist, 1),
                'distance_km': round(dist / 1000, 2),
                'formatted_distance': formatted_dist,
            })

    # Sort ascending by distance (closest first)
    results.sort(key=lambda x: x['distance_meters'])
    return results


@login_required
def discovery_view(request):
    """Discovery dashboard: settings, opt-in toggle, and encounter history."""
    pref, _ = DiscoveryPreference.objects.get_or_create(user=request.user)
    encounters = Encounter.objects.filter(
        status__in=['pending', 'user1_accepted', 'user2_accepted', 'both_accepted']
    ).filter(
        expires_at__gt=timezone.now()
    ).filter(
        Q(user1=request.user) | Q(user2=request.user)
    ).order_by('-created_at')[:10]

    return render(request, 'discovery/discovery.html', {
        'preference': pref,
        'encounters': encounters,
    })


@login_required
def nearby_users_view(request):
    """
    Dedicated Nearby Users page with configurable search radius
    and user-consented browser location scanning.
    """
    pref, _ = DiscoveryPreference.objects.get_or_create(user=request.user)

    # Allow custom radius via query param (defaults to user preference or 5000m)
    try:
        radius_param = int(request.GET.get('radius', pref.radius_meters or 5000))
        radius_meters = max(100, min(radius_param, 100000))
    except (ValueError, TypeError):
        radius_meters = pref.radius_meters or 5000

    has_location = (
        pref.is_enabled and
        pref.last_location_lat is not None and
        pref.last_location_lng is not None
    )

    nearby_users = []
    if has_location:
        nearby_users = get_nearby_users(
            request.user,
            pref.last_location_lat,
            pref.last_location_lng,
            radius_meters=radius_meters
        )

    radius_options = [
        {'meters': 1000, 'label': '1 km'},
        {'meters': 3000, 'label': '3 km'},
        {'meters': 5000, 'label': '5 km'},
        {'meters': 10000, 'label': '10 km'},
        {'meters': 25000, 'label': '25 km'},
        {'meters': 50000, 'label': '50 km'},
    ]

    return render(request, 'discovery/nearby_users.html', {
        'preference': pref,
        'has_location': has_location,
        'nearby_users': nearby_users,
        'selected_radius': radius_meters,
        'radius_options': radius_options,
    })


@login_required
@require_POST
def nearby_users_api_view(request):
    """
    API endpoint for browser geolocation:
    Updates current user's location with explicit user consent,
    and returns a filtered list of nearby users within the chosen radius.
    """
    try:
        data = json.loads(request.body)
        lat = float(data['lat'])
        lng = float(data['lng'])
        radius_param = int(data.get('radius_meters', 5000))
        radius_meters = max(100, min(radius_param, 100000))
    except (KeyError, ValueError, json.JSONDecodeError):
        return JsonResponse({'error': 'Invalid location or radius data'}, status=400)

    pref, _ = DiscoveryPreference.objects.get_or_create(user=request.user)
    # User explicitly consented by initiating this scan
    pref.is_enabled = True
    pref.radius_meters = radius_meters
    pref.last_location_lat = lat
    pref.last_location_lng = lng
    pref.last_location_updated = timezone.now()
    pref.save(update_fields=['is_enabled', 'radius_meters', 'last_location_lat', 'last_location_lng', 'last_location_updated'])

    nearby_results = get_nearby_users(request.user, lat, lng, radius_meters=radius_meters)

    users_data = []
    for item in nearby_results:
        u = item['user']
        users_data.append({
            'id': u.pk,
            'username': u.username,
            'display_name': u.get_display_name(),
            'avatar_url': u.get_avatar_url(),
            'bio': u.bio or '',
            'location': u.location or '',
            'is_online': u.is_online,
            'distance_meters': item['distance_meters'],
            'distance_km': item['distance_km'],
            'formatted_distance': item['formatted_distance'],
            'profile_url': f'/accounts/{u.username}/',
            'chat_url': f'/chat/{u.username}/',
        })

    return JsonResponse({
        'success': True,
        'count': len(users_data),
        'radius_meters': radius_meters,
        'users': users_data,
    })


@login_required
@require_POST
def toggle_discovery_view(request):
    """Toggle nearby discovery opt-in on or off."""
    pref, _ = DiscoveryPreference.objects.get_or_create(user=request.user)
    pref.is_enabled = not pref.is_enabled
    pref.save(update_fields=['is_enabled'])
    return JsonResponse({'enabled': pref.is_enabled})


@login_required
@require_POST
def update_radius_view(request):
    """Update user's preferred search radius."""
    try:
        data = json.loads(request.body)
        radius = int(data['radius'])
        if radius < 100 or radius > 100000:
            return JsonResponse({'error': 'Radius out of valid range (100m - 100km)'}, status=400)
    except (KeyError, ValueError, json.JSONDecodeError):
        return JsonResponse({'error': 'Invalid radius value'}, status=400)

    pref, _ = DiscoveryPreference.objects.get_or_create(user=request.user)
    pref.radius_meters = radius
    pref.save(update_fields=['radius_meters'])
    return JsonResponse({'success': True, 'radius_meters': radius})


@login_required
@require_POST
def update_location_view(request):
    """
    Receive user's location, record encounter detection if users are in proximity,
    and trigger real-time notifications.
    """
    try:
        data = json.loads(request.body)
        lat = float(data['lat'])
        lng = float(data['lng'])
        custom_radius = data.get('radius_meters')
    except (KeyError, ValueError, json.JSONDecodeError):
        return JsonResponse({'error': 'Invalid location data'}, status=400)

    pref, _ = DiscoveryPreference.objects.get_or_create(user=request.user)
    if not pref.is_enabled:
        return JsonResponse({'error': 'Discovery is disabled'}, status=403)

    pref.update_location(lat, lng)
    if custom_radius:
        pref.radius_meters = int(custom_radius)
        pref.save(update_fields=['radius_meters'])

    radius = pref.radius_meters or getattr(settings, 'NEARBY_RADIUS_METERS', 5000)
    cooldown_hours = getattr(settings, 'ENCOUNTER_COOLDOWN_HOURS', 1)
    cooldown_time = timezone.now() - timezone.timedelta(hours=cooldown_hours)

    nearby_prefs = DiscoveryPreference.objects.filter(
        is_enabled=True,
        show_to_others=True,
        last_location_updated__gte=timezone.now() - timezone.timedelta(minutes=60)
    ).exclude(user=request.user).select_related('user')

    encounters_created = 0
    from notifications.utils import create_notification

    for other_pref in nearby_prefs:
        other_user = other_pref.user

        if BlockedUser.objects.filter(
            blocker__in=[request.user, other_user],
            blocked__in=[request.user, other_user]
        ).exists():
            continue

        dist = haversine_distance(
            lat, lng,
            other_pref.last_location_lat,
            other_pref.last_location_lng
        )
        if dist > radius:
            continue

        recent = Encounter.objects.filter(
            Q(user1=request.user, user2=other_user) | Q(user1=other_user, user2=request.user),
            created_at__gte=cooldown_time,
        ).exists()
        if recent:
            continue

        encounter = Encounter.objects.create(
            user1=request.user,
            user2=other_user,
            estimated_distance_meters=round(dist, 1),
            expires_at=timezone.now() + timezone.timedelta(hours=24),
        )
        encounters_created += 1

        create_notification(
            recipient=request.user,
            notification_type='nearby',
            title='Someone nearby is using MeetUp Chat',
            message=f'{other_user.get_display_name()} is within {int(dist)}m of you. Check Discovery to connect!',
            url=f'/discovery/encounter/{encounter.pk}/',
            related_encounter_id=encounter.pk,
        )
        create_notification(
            recipient=other_user,
            notification_type='nearby',
            title='Someone nearby is using MeetUp Chat',
            message='Someone nearby opted into MeetUp Chat Discovery. Would you like to connect?',
            url=f'/discovery/encounter/{encounter.pk}/',
            related_encounter_id=encounter.pk,
        )

    return JsonResponse({'encounters_created': encounters_created, 'radius_meters': radius})


@login_required
def encounter_detail_view(request, pk):
    """View details of a specific encounter."""
    encounter = get_object_or_404(Encounter, pk=pk)
    if not encounter.is_participant(request.user):
        return JsonResponse({'error': 'Forbidden'}, status=403)

    other_user = encounter.get_other_user(request.user)
    is_user1 = request.user == encounter.user1
    user_accepted = encounter.user1_accepted if is_user1 else encounter.user2_accepted

    return render(request, 'discovery/encounter_detail.html', {
        'encounter': encounter,
        'other_user': other_user,
        'user_accepted': user_accepted,
    })


@login_required
@require_POST
def accept_encounter_view(request, pk):
    """Accept an encounter connection request."""
    encounter = get_object_or_404(Encounter, pk=pk)
    if not encounter.is_participant(request.user):
        return JsonResponse({'error': 'Forbidden'}, status=403)

    if encounter.is_expired():
        return JsonResponse({'error': 'Encounter has expired'}, status=400)

    both_accepted = encounter.accept(request.user)
    other_user = encounter.get_other_user(request.user)

    if both_accepted:
        from chat.models import Conversation
        conv, _ = Conversation.get_or_create_conversation(encounter.user1, encounter.user2)
        encounter.conversation = conv
        encounter.save(update_fields=['conversation'])

        from notifications.utils import create_notification
        create_notification(
            recipient=other_user,
            sender=request.user,
            notification_type='connection_accepted',
            title='Your nearby connection was accepted!',
            message=f'{request.user.get_display_name()} accepted your nearby encounter connection!',
            url=f'/chat/{request.user.username}/',
        )
        return JsonResponse({
            'both_accepted': True,
            'chat_url': f'/chat/{other_user.username}/',
        })
    else:
        from notifications.utils import create_notification
        create_notification(
            recipient=other_user,
            sender=request.user,
            notification_type='connection_request',
            title='Nearby user wants to connect',
            message=f'{request.user.get_display_name()} wants to connect with you from Discovery.',
            url=f'/discovery/encounter/{encounter.pk}/',
            related_encounter_id=encounter.pk,
        )
        return JsonResponse({'both_accepted': False})


@login_required
@require_POST
def decline_encounter_view(request, pk):
    """Decline an encounter connection request."""
    encounter = get_object_or_404(Encounter, pk=pk)
    if not encounter.is_participant(request.user):
        return JsonResponse({'error': 'Forbidden'}, status=403)
    encounter.decline()
    return JsonResponse({'success': True})
