from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse

User = get_user_model()


class UserModelTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='Password123!',
            display_name='Alice Wonder'
        )
        self.user2 = User.objects.create_user(
            username='bob',
            email='bob@example.com',
            password='Password123!',
            display_name='Bob Builder'
        )

    def test_custom_user_creation(self):
        self.assertEqual(self.user1.get_display_name(), 'Alice Wonder')
        self.assertEqual(self.user1.get_avatar_url(), '/static/images/default_avatar.png')
        self.assertTrue(hasattr(self.user1, 'discovery_preference'))

    def test_follow_relationship(self):
        from accounts.models import Follow
        Follow.objects.create(follower=self.user1, following=self.user2)
        self.assertTrue(self.user1.is_following(self.user2))
        self.assertTrue(self.user2.is_followed_by(self.user1))
        self.assertEqual(self.user1.get_following_count(), 1)
        self.assertEqual(self.user2.get_followers_count(), 1)

    def test_auth_views(self):
        client = Client()
        res_login = client.get(reverse('login'))
        self.assertEqual(res_login.status_code, 200)

        res_register = client.get(reverse('register'))
        self.assertEqual(res_register.status_code, 200)

