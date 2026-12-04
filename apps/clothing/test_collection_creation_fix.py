from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Collection


class NativeCollectionCreationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='native_collection_test', password='Test-only-pass-920!')
        self.client.force_login(self.user)
        self.key = f'user:{self.user.pk}'

    def create(self, route, name):
        return self.client.post(reverse(route), {'action': 'create', 'collection_form': 'native', 'name': name})

    def test_create_from_profile(self):
        response = self.create('profile', 'Workwear')
        self.assertRedirects(response, reverse('profile') + '?tab=collections', fetch_redirect_response=False)
        self.assertTrue(Collection.objects.filter(owner_key=self.key, name='Workwear').exists())

    def test_create_from_wardrobe(self):
        response = self.create('wardrobe', 'Weekend')
        self.assertRedirects(response, reverse('wardrobe') + '?show_collections=1', fetch_redirect_response=False)
        self.assertTrue(Collection.objects.filter(owner_key=self.key, name='Weekend').exists())

    def test_duplicate_and_empty_names(self):
        self.create('profile', 'Existing')
        self.create('wardrobe', 'Existing')
        self.create('profile', '   ')
        self.assertEqual(Collection.objects.filter(owner_key=self.key).count(), 1)

    def test_original_json_api_preserved(self):
        response = self.client.post(reverse('wardrobe_collections'), {'action': 'create', 'name': 'API'}, HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Collection.objects.filter(owner_key=self.key, pk=response.json()['id']).exists())

    def test_guest_cannot_create(self):
        self.client.logout()
        self.create('profile', 'Not allowed')
        self.assertFalse(Collection.objects.filter(name='Not allowed').exists())
