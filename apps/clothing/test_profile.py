from django.contrib.auth import get_user_model
"""Profile ownership, avatar settings and outfit integration tests."""
from django.test import override_settings
from django.test import Client, TestCase
from django.urls import reverse

from .character import CHOICES, character_context
from .models import CharacterSelection, ClothingItem, Outfit, OutfitPlan, PersonalProfile
from config.guest_access import GUEST_KEY
from .wardrobe_views import today


@override_settings(WEARLY_DEMO_ENABLED=False)
class ProfileTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username='test_owner', password='Test-only-Password!47')
        self.client.force_login(user)
        self.key = f'user:{user.pk}'
        self.item = ClothingItem.objects.create(owner_key=self.key, name='Blue shirt', category='Tops', subcategory='Shirt', primary_color='Blue', image=b'png', favourite=True)
        self.look = Outfit.objects.create(owner_key=self.key, name='My look')
        self.look.items.add(self.item)
        self.other = Outfit.objects.create(owner_key='other', name='Private look')
        self.other_item = ClothingItem.objects.create(owner_key='other', name='Other shirt', category='Tops', primary_color='Black', image=b'png')
        self.other.items.add(self.other_item)

    def test_profile_page_and_guest_session(self):
        response = self.client.get(reverse('profile'))
        self.assertContains(response, 'Blue shirt')
        self.assertNotContains(response, 'Other shirt')
        other = Client()
        self.assertRedirects(other.get(reverse('profile')), reverse('login'))
        self.assertEqual(other.post(reverse('start_guest')).status_code, 302)
        self.assertNotEqual(other.session[GUEST_KEY], self.key)
        self.assertNotContains(other.get(reverse('profile')), 'Blue shirt')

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

    def test_character_is_independent_of_saved_outfits(self):
        before = character_context(self.key)['avatar']
        CharacterSelection.objects.create(owner_key=self.key, outfit=self.look)
        OutfitPlan.objects.create(outfit=self.look, date=today())
        self.assertEqual(character_context(self.key)['avatar'], before)
        self.assertNotContains(self.client.get(reverse('today_character')), 'My look')

    def test_removed_apply_action(self):
        response = self.client.post(reverse('profile_action'), {'action': 'apply', 'outfit': self.look.pk})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(CharacterSelection.objects.filter(owner_key=self.key).exists())

    def test_private_export(self):
        data = self.client.get(reverse('profile_export')).json()
        self.assertEqual([item['name'] for item in data['clothing']], ['Blue shirt'])
        self.assertEqual([outfit['name'] for outfit in data['outfits']], ['My look'])

    def test_tabs(self):
        for tab in ('favourites', 'collections', 'settings'):
            response = self.client.get(reverse('profile') + '?tab=' + tab)
            self.assertEqual(response.status_code, 200)
            self.assertNotContains(response, 'Other shirt')
