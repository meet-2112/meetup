"""Accounts views."""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q
from django.views.decorators.http import require_POST

from .models import User, Follow, BlockedUser, Report
from .forms import RegisterForm, LoginForm, ProfileEditForm
from notifications.utils import create_notification


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.display_name = form.cleaned_data.get('display_name', '')
            user.save()
            login(request, user)
            messages.success(request, f'Welcome to MeetUp Chat, {user.get_display_name()}!')
            return redirect('home')
    else:
        form = RegisterForm()
    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            next_url = request.GET.get('next', '/')
            messages.success(request, f'Welcome back, {user.get_display_name()}!')
            return redirect(next_url)
    else:
        form = LoginForm()
    return render(request, 'accounts/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


@login_required
def profile_view(request, username):
    profile_user = get_object_or_404(User, username=username)
    is_own_profile = request.user == profile_user
    is_following = request.user.is_following(profile_user)
    is_blocked = request.user.has_blocked(profile_user)
    blocked_by = profile_user.has_blocked(request.user)

    posts = profile_user.posts.all() if not blocked_by else []

    context = {
        'profile_user': profile_user,
        'posts': posts,
        'is_own_profile': is_own_profile,
        'is_following': is_following,
        'is_blocked': is_blocked,
        'blocked_by': blocked_by,
        'followers_count': profile_user.get_followers_count(),
        'following_count': profile_user.get_following_count(),
        'posts_count': profile_user.get_posts_count(),
    }
    return render(request, 'accounts/profile.html', context)


@login_required
def edit_profile_view(request):
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('profile', username=request.user.username)
    else:
        form = ProfileEditForm(instance=request.user)
    return render(request, 'accounts/edit_profile.html', {'form': form})


@login_required
def followers_view(request, username):
    profile_user = get_object_or_404(User, username=username)
    followers = User.objects.filter(following__following=profile_user)
    following_ids = set(request.user.following.values_list('following_id', flat=True))
    return render(request, 'accounts/followers.html', {
        'profile_user': profile_user,
        'users': followers,
        'list_type': 'followers',
        'following_ids': following_ids,
    })


@login_required
def following_view(request, username):
    profile_user = get_object_or_404(User, username=username)
    following = User.objects.filter(followers__follower=profile_user)
    following_ids = set(request.user.following.values_list('following_id', flat=True))
    return render(request, 'accounts/followers.html', {
        'profile_user': profile_user,
        'users': following,
        'list_type': 'following',
        'following_ids': following_ids,
    })


@login_required
def explore_view(request):
    query = request.GET.get('q', '').strip()
    following_ids = set(request.user.following.values_list('following_id', flat=True))
    if query:
        users = User.objects.filter(
            Q(username__icontains=query) | Q(display_name__icontains=query)
        ).exclude(pk=request.user.pk)[:20]
    else:
        # Show users not yet followed
        users = User.objects.exclude(pk=request.user.pk).exclude(pk__in=following_ids).order_by('?')[:20]
    return render(request, 'accounts/explore.html', {
        'users': users,
        'query': query,
        'following_ids': following_ids,
    })


@login_required
@require_POST
def follow_toggle_view(request, username):
    target_user = get_object_or_404(User, username=username)
    if target_user == request.user:
        return JsonResponse({'error': 'Cannot follow yourself'}, status=400)

    if request.user.has_blocked(target_user) or target_user.has_blocked(request.user):
        return JsonResponse({'error': 'Action not allowed'}, status=403)

    follow_obj, created = Follow.objects.get_or_create(
        follower=request.user,
        following=target_user
    )
    if not created:
        follow_obj.delete()
        action = 'unfollowed'
    else:
        action = 'followed'
        create_notification(
            recipient=target_user,
            sender=request.user,
            notification_type='follow',
            title=f'{request.user.get_display_name()} started following you',
            message=f'{request.user.get_display_name()} is now following you.',
            url=f'/accounts/{request.user.username}/',
        )

    return JsonResponse({
        'action': action,
        'followers_count': target_user.get_followers_count(),
    })


@login_required
@require_POST
def block_user_view(request, username):
    target_user = get_object_or_404(User, username=username)
    if target_user == request.user:
        return JsonResponse({'error': 'Cannot block yourself'}, status=400)

    blocked, created = BlockedUser.objects.get_or_create(
        blocker=request.user,
        blocked=target_user
    )
    if created:
        # Remove follow relationships
        Follow.objects.filter(follower=request.user, following=target_user).delete()
        Follow.objects.filter(follower=target_user, following=request.user).delete()
    messages.success(request, f'You have blocked {target_user.username}.')
    return redirect('explore')


@login_required
@require_POST
def unblock_user_view(request, username):
    target_user = get_object_or_404(User, username=username)
    BlockedUser.objects.filter(blocker=request.user, blocked=target_user).delete()
    messages.success(request, f'You have unblocked {target_user.username}.')
    return redirect('profile', username=username)


@login_required
@require_POST
def report_user_view(request, username):
    target_user = get_object_or_404(User, username=username)
    reason = request.POST.get('reason', 'other')
    description = request.POST.get('description', '')
    Report.objects.get_or_create(
        reporter=request.user,
        reported_user=target_user,
        defaults={'reason': reason, 'description': description}
    )
    messages.success(request, 'Report submitted. Thank you for keeping MeetUp Chat safe.')
    return redirect('profile', username=username)


@login_required
def settings_view(request):
    return render(request, 'accounts/settings.html')
