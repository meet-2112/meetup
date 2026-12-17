from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
import json

from discovery.models import DiscoveryPreference, Encounter
from discovery.views import haversine_distance, get_nearby_users
from accounts.models import BlockedUser
from chat.models import Conversation

User = get_user_model()


class DiscoveryDistanceTests(TestCase):
    def test_haversine_distance_same_point(self):
        """Distance between identical coordinates is 0."""
        dist = haversine_distance(37.7749, -122.4194, 37.7749, -122.4194)
        self.assertAlmostEqual(dist, 0, places=2)

    def test_haversine_distance_approximate_latitude(self):
        """1 degree of latitude is approximately 111.19 km."""
        dist = haversine_distance(0.0, 0.0, 1.0, 0.0)
        self.assertGreater(dist, 110000)
        self.assertLess(dist, 112000)


class DiscoveryNearbyUsersLogicTests(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(username='user_a', password='password123', display_name='User Alpha')
        self.user_b = User.objects.create_user(username='user_b', password='password123', display_name='User Beta')
        self.user_c = User.objects.create_user(username='user_c', password='password123', display_name='User Gamma')
        self.user_d = User.objects.create_user(username='user_d', password='password123', display_name='User Delta')
        self.user_e = User.objects.create_user(username='user_e', password='password123', display_name='User Epsilon')
        self.user_f = User.objects.create_user(username='user_f', password='password123', display_name='User Zeta')
        self.user_g = User.objects.create_user(username='user_g', password='password123', display_name='User Eta')
        self.user_h = User.objects.create_user(username='user_h', password='password123', display_name='User Theta')

        # Note: DiscoveryPreference is created automatically via signal when User is created.
        # We configure preferences for test scenarios:

        # Origin for user_a: 37.7749, -122.4194
        DiscoveryPreference.objects.filter(user=self.user_a).update(
            is_enabled=True,
            show_to_others=True,
            last_location_lat=37.7749,
            last_location_lng=-122.4194,
            last_location_updated=timezone.now(),
        )

        # User B: ~1.1 km north (37.7849, -122.4194) -> Opted in
        DiscoveryPreference.objects.filter(user=self.user_b).update(
            is_enabled=True,
            show_to_others=True,
            last_location_lat=37.7849,
            last_location_lng=-122.4194,
            last_location_updated=timezone.now(),
        )

        # User C: ~12.2 km north (37.8849, -122.4194) -> Outside 5km radius
        DiscoveryPreference.objects.filter(user=self.user_c).update(
            is_enabled=True,
            show_to_others=True,
            last_location_lat=37.8849,
            last_location_lng=-122.4194,
            last_location_updated=timezone.now(),
        )

        # User D: ~1.1 km away, but Discovery is disabled (is_enabled=False)
        DiscoveryPreference.objects.filter(user=self.user_d).update(
            is_enabled=False,
            show_to_others=True,
            last_location_lat=37.7849,
            last_location_lng=-122.4194,
            last_location_updated=timezone.now(),
        )

        # User E: ~1.1 km away, but show_to_others=False
        DiscoveryPreference.objects.filter(user=self.user_e).update(
            is_enabled=True,
            show_to_others=False,
            last_location_lat=37.7849,
            last_location_lng=-122.4194,
            last_location_updated=timezone.now(),
        )

        # User F: Opted in, but has not shared coordinates yet (lat/lng is None)
        DiscoveryPreference.objects.filter(user=self.user_f).update(
            is_enabled=True,
            show_to_others=True,
            last_location_lat=None,
            last_location_lng=None,
        )

        # User G: ~1.1 km away, but blocked by User A
        DiscoveryPreference.objects.filter(user=self.user_g).update(
            is_enabled=True,
            show_to_others=True,
            last_location_lat=37.7849,
            last_location_lng=-122.4194,
            last_location_updated=timezone.now(),
        )
        BlockedUser.objects.create(blocker=self.user_a, blocked=self.user_g)

        # User H: ~1.1 km away, but has blocked User A
        DiscoveryPreference.objects.filter(user=self.user_h).update(
            is_enabled=True,
            show_to_others=True,
            last_location_lat=37.7849,
            last_location_lng=-122.4194,
            last_location_updated=timezone.now(),
        )
        BlockedUser.objects.create(blocker=self.user_h, blocked=self.user_a)

    def test_nearby_users_filtering_within_5km(self):
        """Only User B should be returned within 5 km."""
        results = get_nearby_users(self.user_a, 37.7749, -122.4194, radius_meters=5000)
        result_users = [r['user'] for r in results]

        # User B should be present
        self.assertIn(self.user_b, result_users)
        # Current user must NEVER be in their own nearby list
        self.assertNotIn(self.user_a, result_users)
        # User C is outside the 5km radius
        self.assertNotIn(self.user_c, result_users)
        # User D has discovery turned off
        self.assertNotIn(self.user_d, result_users)
        # User E chose not to be shown
        self.assertNotIn(self.user_e, result_users)
        # User F has no coordinates
        self.assertNotIn(self.user_f, result_users)
        # User G is blocked by User A
        self.assertNotIn(self.user_g, result_users)
        # User H has blocked User A
        self.assertNotIn(self.user_h, result_users)

        self.assertEqual(len(results), 1)
        self.assertIn('distance_meters', results[0])
        self.assertIn('formatted_distance', results[0])

    def test_nearby_users_expanded_radius_includes_user_c(self):
        """Expanding the radius to 15 km should include User C."""
        results = get_nearby_users(self.user_a, 37.7749, -122.4194, radius_meters=15000)
        result_users = [r['user'] for r in results]

        self.assertIn(self.user_b, result_users)
        self.assertIn(self.user_c, result_users)
        self.assertEqual(len(results), 2)


class DiscoveryViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='tester', password='password123', display_name='Tester User')
        self.other_user = User.objects.create_user(username='neighbor', password='password123', display_name='Neighbor')

        DiscoveryPreference.objects.filter(user=self.other_user).update(
            is_enabled=True,
            show_to_others=True,
            last_location_lat=37.7800,
            last_location_lng=-122.4194,
            last_location_updated=timezone.now(),
        )

    def test_nearby_users_page_requires_login(self):
        """Unauthenticated access redirects to login."""
        response = self.client.get(reverse('nearby_users'))
        self.assertEqual(response.status_code, 302)

    def test_nearby_users_page_renders_for_authenticated_user(self):
        """Authenticated user can load the Nearby Users page."""
        self.client.login(username='tester', password='password123')
        response = self.client.get(reverse('nearby_users'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'discovery/nearby_users.html')
        self.assertIn('radius_options', response.context)
        self.assertIn('selected_radius', response.context)

    def test_nearby_users_api_updates_location_and_returns_results(self):
        """POST /discovery/api/nearby-users/ saves coordinates and returns distance-filtered users."""
        self.client.login(username='tester', password='password123')
        payload = {
            'lat': 37.7749,
            'lng': -122.4194,
            'radius_meters': 5000,
        }
        response = self.client.post(
            reverse('nearby_users_api'),
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['count'], 1)
        self.assertEqual(data['users'][0]['username'], 'neighbor')
        self.assertEqual(data['users'][0]['id'], self.other_user.pk)
        self.assertIn('distance_meters', data['users'][0])

        # Verify preference was updated in DB
        pref = DiscoveryPreference.objects.get(user=self.user)
        self.assertTrue(pref.is_enabled)
        self.assertAlmostEqual(pref.last_location_lat, 37.7749)
        self.assertAlmostEqual(pref.last_location_lng, -122.4194)

    def test_toggle_discovery(self):
        """POST /discovery/toggle/ flips discovery is_enabled."""
        self.client.login(username='tester', password='password123')
        DiscoveryPreference.objects.filter(user=self.user).update(is_enabled=False)

        res = self.client.post(reverse('toggle_discovery'))
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()['enabled'])
        pref = DiscoveryPreference.objects.get(user=self.user)
        self.assertTrue(pref.is_enabled)

    def test_update_radius_view(self):
        """POST /discovery/update-radius/ updates search radius."""
        self.client.login(username='tester', password='password123')
        res = self.client.post(
            reverse('update_radius'),
            data=json.dumps({'radius': 10000}),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['radius_meters'], 10000)

        pref = DiscoveryPreference.objects.get(user=self.user)
        self.assertEqual(pref.radius_meters, 10000)

    def test_encounter_detail_and_mutual_acceptance(self):
        """Encounter detail loads and mutual acceptance opens a chat conversation."""
        self.client.login(username='tester', password='password123')
        encounter = Encounter.objects.create(
            user1=self.user,
            user2=self.other_user,
            estimated_distance_meters=550.0,
            expires_at=timezone.now() + timezone.timedelta(hours=24),
        )

        detail_url = reverse('encounter_detail', kwargs={'pk': encounter.pk})
        res = self.client.get(detail_url)
        self.assertEqual(res.status_code, 200)
        self.assertTemplateUsed(res, 'discovery/encounter_detail.html')

        # Accept as user1
        accept_url = reverse('accept_encounter', kwargs={'pk': encounter.pk})
        res1 = self.client.post(accept_url)
        self.assertEqual(res1.status_code, 200)
        self.assertFalse(res1.json()['both_accepted'])

        # Accept as user2
        self.client.login(username='neighbor', password='password123')
        res2 = self.client.post(accept_url)
        self.assertEqual(res2.status_code, 200)
        self.assertTrue(res2.json()['both_accepted'])
        self.assertIn('chat_url', res2.json())

        # Verify chat conversation was created
        encounter.refresh_from_db()
        self.assertIsNotNone(encounter.conversation)
        self.assertTrue(encounter.conversation.participants.filter(pk=self.user.pk).exists())
        self.assertTrue(encounter.conversation.participants.filter(pk=self.other_user.pk).exists())
