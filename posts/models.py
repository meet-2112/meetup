"""Posts app models."""

import os
from django.db import models
from django.conf import settings
from django.utils import timezone


ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
MAX_IMAGE_SIZE_MB = 10


def post_image_path(instance, filename):
    ext = filename.rsplit('.', 1)[-1].lower()
    return f'posts/user_{instance.author.pk}/{filename}'


class Post(models.Model):
    """A social media post with an image and caption."""
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='posts'
    )
    image = models.ImageField(upload_to=post_image_path)
    caption = models.TextField(max_length=2200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        db_table = 'posts_post'

    def __str__(self):
        return f'Post by {self.author.username} at {self.created_at}'

    def get_likes_count(self):
        return self.likes.count()

    def get_comments_count(self):
        return self.comments.count()

    def is_liked_by(self, user):
        if user.is_anonymous:
            return False
        return self.likes.filter(user=user).exists()


class Like(models.Model):
    """Like on a post."""
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='likes')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='likes'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('post', 'user')
        db_table = 'posts_like'

    def __str__(self):
        return f'{self.user} liked post {self.post.pk}'


class Comment(models.Model):
    """Comment on a post."""
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='comments'
    )
    text = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        db_table = 'posts_comment'

    def __str__(self):
        return f'Comment by {self.author.username} on post {self.post.pk}'
