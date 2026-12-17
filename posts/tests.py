from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from posts.models import Post, Like, Comment

User = get_user_model()


class PostModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='charlie',
            password='Password123!',
            display_name='Charlie Brown'
        )
        self.user2 = User.objects.create_user(
            username='dana',
            password='Password123!',
            display_name='Dana Scully'
        )
        # 1x1 GIF
        gif = (
            b'\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff'
            b'\x00\x00\x00\x21\xf9\x04\x01\x00\x00\x00\x00\x2c\x00\x00\x00\x00'
            b'\x01\x00\x01\x00\x00\x02\x02\x44\x01\x00\x3b'
        )
        self.image = SimpleUploadedFile('test.gif', gif, content_type='image/gif')
        self.post = Post.objects.create(author=self.user, image=self.image, caption='Hello World!')

    def test_post_creation(self):
        self.assertEqual(self.post.caption, 'Hello World!')
        self.assertEqual(self.post.get_likes_count(), 0)
        self.assertEqual(self.post.get_comments_count(), 0)

    def test_like_and_comment(self):
        like = Like.objects.create(post=self.post, user=self.user2)
        self.assertTrue(self.post.is_liked_by(self.user2))
        self.assertFalse(self.post.is_liked_by(self.user))
        self.assertEqual(self.post.get_likes_count(), 1)

        comment = Comment.objects.create(post=self.post, author=self.user2, text='Awesome post!')
        self.assertEqual(self.post.get_comments_count(), 1)

    def test_home_feed_view(self):
        client = Client()
        # Anonymous user should redirect to login
        res = client.get(reverse('home'))
        self.assertEqual(res.status_code, 302)

        client.force_login(self.user)
        res = client.get(reverse('home'))
        self.assertEqual(res.status_code, 200)

