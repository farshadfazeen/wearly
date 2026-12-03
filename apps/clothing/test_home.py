"""Dashboard, demo access and owner-isolated recommendation tests."""
from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.core import signing
from django.test import TestCase, override_settings
from django.urls import reverse

from .home_views import daily_streak
from .models import CharacterSelection, ClothingItem, Outfit, OutfitPlan, WearEvent
from .views import COOKIE, SALT
from .wardrobe_views import today


@override_settings(DEBUG=True, WEARLY_DEMO_ENABLED=True, MIDDLEWARE=[entry for entry in settings.MIDDLEWARE if entry != 'config.demo_access.DemoAccessMiddleware'] + ['config.demo_access.DemoAccessMiddleware'])
class HomeTests(TestCase):
    def setUp(self):
        self.client.cookies[COOKIE] = signing.dumps('home-owner', salt=SALT)
        self.top = ClothingItem.objects.create(owner_key='home-owner', name='White shirt', category='Tops', subcategory='Shirt', primary_color='White', image=b'test')
        self.bottom = ClothingItem.objects.create(owner_key='home-owner', name='Blue jeans', category='Bottoms', subcategory='Jeans', primary_color='Blue', image=b'test')
        self.foreign = ClothingItem.objects.create(owner_key='other', name='Private piece', category='Tops', primary_color='Black', image=b'test')

    def sign_in(self):
        return self.client.post(reverse('login'), {'username': 'admin', 'password': '123'})

    def test_login_and_navigation(self):
        self.assertRedirects(self.client.get(reverse('home')), reverse('login'))
        self.assertEqual(self.client.post(reverse('login'), {'username': 'admin', 'password': 'wrong'}).status_code, 400)
        self.assertRedirects(self.sign_in(), reverse('home'))
        for name in ('home', 'wardrobe', 'add_clothing', 'outfits', 'profile'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        self.assertRedirects(self.client.get(reverse('start')), reverse('home'))
        self.client.post(reverse('logout'))
        self.assertRedirects(self.client.get(reverse('home')), reverse('login'))

    def test_dashboard_private_and_streak(self):
        self.sign_in()
        for day in (today(), today() - timedelta(days=1)):
            WearEvent.objects.create(item=self.top, date=day)
        WearEvent.objects.create(item=self.bottom, date=today())
        response = self.client.get(reverse('home'))
        self.assertEqual(response.context['streak'], 2)
        self.assertContains(response, self.top.name)
        self.assertNotContains(response, self.foreign.name)
        self.assertEqual(daily_streak([today() - timedelta(days=3)], today()), 0)

    def test_suggested_outfit_can_be_saved_and_scheduled(self):
        self.sign_in()
        payload = {'items': [str(self.top.pk), str(self.bottom.pk)], 'action': 'today', 'style': 'Casual'}
        self.client.post(reverse('home_save_look'), payload)
        self.client.post(reverse('home_save_look'), payload)
        outfit = Outfit.objects.get(owner_key='home-owner')
        self.assertEqual(OutfitPlan.objects.filter(outfit=outfit, date=today()).count(), 1)
        self.assertEqual(CharacterSelection.objects.get(owner_key='home-owner').outfit, outfit)
        self.assertEqual(self.client.get(reverse('home')).context['character_outfit'], outfit)

    def test_foreign_or_laundry_items_rejected(self):
        self.sign_in()
        self.client.post(reverse('home_save_look'), {'items': [str(self.foreign.pk)], 'action': 'save'})
        self.top.in_laundry = True
        self.top.save()
        self.client.post(reverse('home_save_look'), {'items': [str(self.top.pk), str(self.bottom.pk)], 'action': 'today'})
        self.assertFalse(Outfit.objects.exists())

    @patch('apps.clothing.home_views.generate')
    def test_visual_refresh(self, generate):
        self.sign_in()
        generate.return_value = ([[self.top, self.bottom]], True)
        response = self.client.post(reverse('home_recommendations'), {'visual': '1', 'style': 'Casual', 'weather': 'Hot'})
        self.assertContains(response, 'Visual AI')
        generate.assert_called_once_with('home-owner', 'Everyday', 'Casual', 'Hot', use_visual=True)

    @override_settings(DEBUG=False)
    def test_demo_cannot_be_used_in_production(self):
        self.assertEqual(self.sign_in().status_code, 400)
        self.assertRedirects(self.client.get(reverse('home')), reverse('login'))
