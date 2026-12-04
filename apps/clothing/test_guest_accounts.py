from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from allauth.socialaccount.models import SocialAccount
from config.guest_access import GUEST_KEY
from .models import ClothingItem, Collection, Outfit, OutfitPlan, PersonalProfile, WearEvent
from datetime import date


@override_settings(WEARLY_DEMO_ENABLED=False)
class GuestAccountTests(TestCase):
    def guest(self):
        self.assertRedirects(self.client.post(reverse('start_guest')), reverse('home'))
        return self.client.session[GUEST_KEY]

    def garment(self, owner):
        return ClothingItem.objects.create(owner_key=owner, name='Guest shirt', category='Tops', primary_color='Black', image=b'test')

    def test_guest_workspace_is_private_and_editable(self):
        key = self.guest()
        item = self.garment(key)
        response = self.client.post(reverse('profile_action'), {'action': 'details', 'display_name': 'Guest name', 'username': 'guestname', 'bio': 'Hello'})
        self.assertEqual(response.status_code, 302)
        profile = self.client.get(reverse('profile'))
        self.assertContains(profile, 'Guest name')
        self.assertContains(profile, 'Guest mode')
        settings = self.client.get(reverse('profile') + '?tab=settings')
        self.assertNotContains(settings, 'Delete account')
        self.assertNotContains(settings, 'Log out')
        self.assertContains(self.client.get(reverse('wardrobe')), 'Guest shirt')
        other = Client()
        other.post(reverse('start_guest'))
        self.assertNotContains(other.get(reverse('wardrobe')), 'Guest shirt')
        self.assertEqual(other.get(reverse('clothing_image', args=[item.pk])).status_code, 404)

    def test_registration_transfers_guest_data(self):
        key = self.guest()
        item = self.garment(key)
        group = Collection.objects.create(owner_key=key, name='Daily')
        group.items.add(item)
        outfit = Outfit.objects.create(owner_key=key, name='Look')
        outfit.items.add(item)
        plan = OutfitPlan.objects.create(outfit=outfit, date=date.today())
        self.client.post(reverse('profile_action'), {'action': 'details', 'display_name': 'Guest name'})
        self.assertRedirects(self.client.post(reverse('register'), {'full_name': 'Test User', 'email': 'guest@example.com', 'password': 'Test-only-Password!47', 'confirm_password': 'Test-only-Password!47'}), reverse('home'))
        user = get_user_model().objects.get(email='guest@example.com')
        target = f'user:{user.pk}'
        item.refresh_from_db(); group.refresh_from_db(); outfit.refresh_from_db()
        self.assertEqual(item.owner_key, target)
        self.assertEqual(group.owner_key, target)
        self.assertEqual(outfit.owner_key, target)
        self.assertTrue(OutfitPlan.objects.filter(pk=plan.pk).exists())
        self.assertEqual(PersonalProfile.objects.get(owner_key=target).display_name, 'Guest name')
        self.assertNotIn(GUEST_KEY, self.client.session)

    def test_google_account_profile_and_delete(self):
        user = get_user_model().objects.create_user(username='googleuser', email='google@example.com')
        SocialAccount.objects.create(user=user, provider='google', uid='test-google-id', extra_data={'email': user.email})
        self.client.force_login(user)
        self.assertContains(self.client.get(reverse('profile')), 'Google account connected')
        self.assertContains(self.client.get(reverse('profile')), user.email)
        item = self.garment(f'user:{user.pk}')
        other = get_user_model().objects.create_user(username='another')
        other_item = self.garment(f'user:{other.pk}')
        self.assertEqual(self.client.post(reverse('delete_account'), {'confirmation': 'no'}).status_code, 400)
        self.assertTrue(ClothingItem.objects.filter(pk=item.pk).exists())
        self.assertRedirects(self.client.post(reverse('delete_account'), {'confirmation': 'DELETE'}), reverse('welcome'))
        self.assertFalse(get_user_model().objects.filter(pk=user.pk).exists())
        self.assertFalse(ClothingItem.objects.filter(pk=item.pk).exists())
        self.assertTrue(ClothingItem.objects.filter(pk=other_item.pk).exists())

    def test_guest_cannot_delete_account(self):
        key = self.guest()
        item = self.garment(key)
        self.assertRedirects(self.client.post(reverse('delete_account'), {'confirmation': 'DELETE'}), reverse('profile'))
        self.assertTrue(ClothingItem.objects.filter(pk=item.pk).exists())
