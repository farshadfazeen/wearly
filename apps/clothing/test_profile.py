"""Profile ownership, avatar settings and outfit integration tests."""
from django.conf import settings
from django.test import override_settings
from django.core import signing
from django.test import Client, TestCase
from django.urls import reverse

from .character import CHOICES, character_context, today_character_context
from .models import CharacterSelection, ClothingItem, Outfit, OutfitPlan, PersonalProfile
from .views import COOKIE, SALT
from .wardrobe_views import today


@override_settings(MIDDLEWARE=[entry for entry in settings.MIDDLEWARE if entry != "config.demo_access.DemoAccessMiddleware"])
class ProfileTests(TestCase):
    def setUp(self):
        self.key = 'profile-test-owner'
        self.client.cookies[COOKIE] = signing.dumps(self.key, salt=SALT)
        self.item = ClothingItem.objects.create(owner_key=self.key, name='Blue shirt', category='Tops', subcategory='Shirt', primary_color='Blue', image=b'png', favourite=True)
        self.look = Outfit.objects.create(owner_key=self.key, name='My look')
        self.look.items.add(self.item)
        self.other = Outfit.objects.create(owner_key='other', name='Private look')
        self.other_item = ClothingItem.objects.create(owner_key='other', name='Other shirt', category='Tops', primary_color='Black', image=b'png')
        self.other.items.add(self.other_item)

    def test_profile_page_and_cookie(self):
        response = self.client.get(reverse('profile'))
        self.assertContains(response, 'Blue shirt')
        self.assertNotContains(response, 'Other shirt')
        self.assertIn(COOKIE, Client().get(reverse('profile')).cookies)

    def test_avatar_preferences_and_validation(self):
        choices = {field: values[0] for field, values in CHOICES.items()}
        response = self.client.post(reverse('profile_action'), {'action': 'avatar', **choices})
        self.assertRedirects(response, reverse('profile') + '?tab=pieces')
        self.assertEqual(PersonalProfile.objects.get(owner_key=self.key).skin, choices['skin'])
        self.client.post(reverse('profile_action'), {'action': 'avatar', **choices, 'skin': 'invalid'})
        self.assertEqual(PersonalProfile.objects.get(owner_key=self.key).skin, choices['skin'])

    def test_extended_avatar_preferences(self):
        choices = {field: values[0] for field, values in CHOICES.items()}
        choices.update(hair_style='locs', eye_shape='narrow', mouth='smirk', headphones='on')
        self.client.post(reverse('profile_action'), {'action': 'avatar', **choices})
        saved = PersonalProfile.objects.get(owner_key=self.key)
        self.assertEqual(saved.headphones, 'on')
        self.assertEqual(saved.hair_style, 'locs')
        self.assertEqual(saved.eye_shape, 'narrow')
        self.assertContains(self.client.get(reverse('profile')), 'data-mouth="smirk"')
        self.assertEqual(self.client.get(reverse('profile_export')).json()['profile']['headphones'], 'on')

    def test_apply_and_reuse_character(self):
        self.client.post(reverse('profile_action'), {'action': 'apply', 'outfit': self.look.pk})
        self.assertEqual(CharacterSelection.objects.get(owner_key=self.key).outfit, self.look)
        self.assertEqual(character_context(self.key)['avatar']['top'], '#2864be')
        self.assertEqual(self.client.post(reverse('profile_action'), {'action': 'apply', 'outfit': self.other.pk}).status_code, 404)

    def test_today_prefers_calendar(self):
        OutfitPlan.objects.create(outfit=self.look, date=today())
        self.assertEqual(today_character_context(self.key)['character_outfit'], self.look)
        self.assertContains(self.client.get(reverse('today_character')), 'My look')

    def test_private_export(self):
        data = self.client.get(reverse('profile_export')).json()
        self.assertEqual([item['name'] for item in data['clothing']], ['Blue shirt'])
        self.assertEqual([outfit['name'] for outfit in data['outfits']], ['My look'])

    def test_tabs(self):
        for tab in ('favourites', 'collections', 'settings'):
            response = self.client.get(reverse('profile') + '?tab=' + tab)
            self.assertEqual(response.status_code, 200)
            self.assertNotContains(response, 'Other shirt')
