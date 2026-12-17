"""Accounts API serializers."""

from rest_framework import serializers
from .models import User, Follow


class UserPublicSerializer(serializers.ModelSerializer):
    followers_count = serializers.SerializerMethodField()
    following_count = serializers.SerializerMethodField()
    posts_count = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id', 'username', 'display_name', 'bio', 'avatar_url',
            'website', 'location', 'is_online', 'last_seen',
            'followers_count', 'following_count', 'posts_count', 'is_following',
        )

    def get_followers_count(self, obj):
        return obj.get_followers_count()

    def get_following_count(self, obj):
        return obj.get_following_count()

    def get_posts_count(self, obj):
        return obj.get_posts_count()

    def get_avatar_url(self, obj):
        return obj.get_avatar_url()

    def get_is_following(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return request.user.is_following(obj)
        return False
