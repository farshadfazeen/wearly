from django.conf import settings
from django.test import override_settings
from datetime import timedelta
from unittest.mock import patch

from django.core import signing
from django.test import TestCase
from django.urls import reverse

from .models import CharacterSelection, ClothingItem, Outfit, OutfitPlan, WearEvent
from .stylist import generate
from .views import COOKIE, SALT
from .wardrobe_views import today


@override_settings(MIDDLEWARE=[entry for entry in settings.MIDDLEWARE if entry != "config.demo_access.DemoAccessMiddleware"])
class OutfitTests(TestCase):
    def setUp(self):
        self.client.cookies[COOKIE] = signing.dumps('outfit-owner', salt=SALT)
        self.top = self.item('White shirt', 'Tops', 'Shirt', 'White')
        self.bottom = self.item('Blue jeans', 'Bottoms', 'Jeans', 'Blue')
        self.shoes = self.item('White sneakers', 'Footwear', 'Sneakers', 'White')
        self.foreign = self.item('Private top', 'Tops', 'T-shirt', 'Black', owner='another-owner')

    def item(self, name, category, subtype, color, owner='outfit-owner'):
        return ClothingItem.objects.create(owner_key=owner, name=name, category=category,
            subcategory=subtype, primary_color=color, image=b'test')

    def save(self, **extra):
        return self.client.post(reverse('outfit_save'), {'name': 'Weekend',
            'items': [str(self.top.pk), str(self.bottom.pk)], **extra})

    def test_pages_render(self):
        for route in ('outfits', 'outfit_calendar', 'outfit_stylist'):
            self.assertEqual(self.client.get(reverse(route)).status_code, 200)
        self.assertNotContains(self.client.get(reverse('outfits')), self.foreign.name)

    def test_save_edit_favourite_and_apply(self):
        self.assertEqual(self.save().status_code, 302)
        outfit = Outfit.objects.get(owner_key='outfit-owner')
        self.assertEqual(outfit.items.count(), 2)
        self.save(outfit_id=outfit.pk, name='New name', apply='1')
        outfit.refresh_from_db()
        self.assertEqual(outfit.name, 'New name')
        self.assertEqual(CharacterSelection.objects.get(owner_key='outfit-owner').outfit, outfit)
        self.assertEqual(self.client.get(reverse('outfit_character')).json()['outfit']['name'], 'New name')
        self.client.post(reverse('outfit_action', args=[outfit.pk]), {'action': 'favourite'})
        outfit.refresh_from_db()
        self.assertTrue(outfit.favourite)

    def test_foreign_clothing_cannot_be_saved(self):
        self.save(items=[str(self.foreign.pk)])
        self.assertFalse(Outfit.objects.exists())
        foreign_outfit = Outfit.objects.create(owner_key='another-owner', name='Private look')
        self.assertEqual(self.client.post(reverse('outfit_action', args=[foreign_outfit.pk]), {'action': 'delete'}).status_code, 404)
        self.assertEqual(self.client.get(reverse('outfits'), {'edit': foreign_outfit.pk}).status_code, 404)

    def test_schedule_calendar_and_wear(self):
        self.save()
        outfit = Outfit.objects.get()
        self.client.post(reverse('outfit_calendar'), {'outfit': outfit.pk, 'date': today().isoformat(), 'action': 'schedule'})
        plan = OutfitPlan.objects.get()
        self.assertContains(self.client.get(reverse('outfit_calendar')), 'Weekend')
        self.client.post(reverse('outfit_plan_action', args=[plan.pk]), {'action': 'worn'})
        self.client.post(reverse('outfit_plan_action', args=[plan.pk]), {'action': 'worn'})
        self.assertEqual(WearEvent.objects.count(), 2)
        plan.refresh_from_db()
        self.assertTrue(plan.worn)
        self.client.post(reverse('outfit_plan_action', args=[plan.pk]), {'action': 'remove'})
        self.assertEqual(WearEvent.objects.count(), 2)

    def test_future_outfit_cannot_be_marked_worn(self):
        self.save()
        plan = OutfitPlan.objects.create(outfit=Outfit.objects.get(), date=today() + timedelta(days=2))
        self.client.post(reverse('outfit_plan_action', args=[plan.pk]), {'action': 'worn'})
        self.assertFalse(WearEvent.objects.exists())

    def test_stylist_uses_owned_available_items(self):
        self.shoes.in_laundry = True
        self.shoes.save(update_fields=['in_laundry'])
        looks, used = generate('outfit-owner', 'Everyday', 'Casual', 'Mild', self.top.pk, False)
        self.assertFalse(used)
        self.assertTrue(looks)
        self.assertIn(self.top, looks[0])
        self.assertIn(self.bottom, looks[0])
        self.assertNotIn(self.shoes, looks[0])
        self.assertNotIn(self.foreign, looks[0])
        response = self.client.post(reverse('outfit_stylist'), {'occasion': 'Everyday', 'style': 'Casual', 'weather': 'Mild'})
        self.assertContains(response, 'Your recommendations')

    @patch('apps.clothing.stylist.visual_scores', return_value=({}, True))
    def test_visual_stylist_path(self, mocked):
        looks, used = generate('outfit-owner', 'Everyday', 'Casual', 'Mild', use_visual=True)
        self.assertTrue(used)
        self.assertTrue(looks)
        mocked.assert_called_once()
