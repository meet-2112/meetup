"""Accounts app models."""

import os
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


def user_avatar_path(instance, filename):
    ext = filename.rsplit('.', 1)[-1].lower()
    return f'avatars/user_{instance.pk}/{filename}'


class User(AbstractUser):
    """Extended user model with profile fields."""
    display_name = models.CharField(max_length=100, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    avatar = models.ImageField(upload_to=user_avatar_path, null=True, blank=True)
    website = models.URLField(blank=True)
    location = models.CharField(max_length=100, blank=True)
    is_private = models.BooleanField(default=False)
    is_online = models.BooleanField(default=False)
    last_seen = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'accounts_user'

    def __str__(self):
        return self.username

    def get_display_name(self):
        return self.display_name or self.username

    def get_avatar_url(self):
        if self.avatar:
            return self.avatar.url
        return '/static/images/default_avatar.png'

    def get_followers_count(self):
        return self.followers.count()

    def get_following_count(self):
        return self.following.count()

    def get_posts_count(self):
        return self.posts.count()

    def is_following(self, user):
        return self.following.filter(following=user).exists()

    def is_followed_by(self, user):
        return self.followers.filter(follower=user).exists()

    def is_blocked_by(self, user):
        return BlockedUser.objects.filter(blocker=user, blocked=self).exists()

    def has_blocked(self, user):
        return BlockedUser.objects.filter(blocker=self, blocked=user).exists()


class Follow(models.Model):
    """Follow relationship between users."""
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following')
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followers')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('follower', 'following')
        db_table = 'accounts_follow'

    def __str__(self):
        return f'{self.follower} follows {self.following}'


class BlockedUser(models.Model):
    """Track blocked user relationships."""
    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocked_users')
    blocked = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocked_by_users')
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('blocker', 'blocked')
        db_table = 'accounts_blocked_user'

    def __str__(self):
        return f'{self.blocker} blocked {self.blocked}'


class Report(models.Model):
    """User abuse reports."""
    REASON_CHOICES = [
        ('spam', 'Spam'),
        ('harassment', 'Harassment'),
        ('inappropriate', 'Inappropriate Content'),
        ('fake', 'Fake Account'),
        ('other', 'Other'),
    ]
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_made')
    reported_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_received')
    reason = models.CharField(max_length=20, choices=REASON_CHOICES)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed = models.BooleanField(default=False)

    class Meta:
        unique_together = ('reporter', 'reported_user')
        db_table = 'accounts_report'

    def __str__(self):
        return f'{self.reporter} reported {self.reported_user}'
