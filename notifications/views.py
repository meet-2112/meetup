"""Notifications views."""

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import Notification


@login_required
def notification_list_view(request):
    notifications = request.user.notifications.select_related('sender').all()[:50]
    return render(request, 'notifications/notification_list.html', {
        'notifications': notifications,
    })


@login_required
@require_POST
def mark_read_view(request, pk):
    try:
        notif = request.user.notifications.get(pk=pk)
        notif.mark_as_read()
        return JsonResponse({'success': True})
    except Notification.DoesNotExist:
        return JsonResponse({'error': 'Not found'}, status=404)


@login_required
@require_POST
def mark_all_read_view(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return JsonResponse({'success': True})


@login_required
def unread_count_view(request):
    count = request.user.notifications.filter(is_read=False).count()
    return JsonResponse({'count': count})
