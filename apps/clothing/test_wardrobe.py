from django.contrib.auth import get_user_model
from django.test import override_settings
from datetime import timedelta

from django.test import TestCase
from django.urls import reverse

from .models import ClothingItem, Collection, WearEvent
from config.guest_access import GUEST_KEY
from .wardrobe_views import today


@override_settings(WEARLY_DEMO_ENABLED=False)
class WardrobeTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username='test_owner', password='Test-only-Password!47')
        self.client.force_login(user)
        self.key = f'user:{user.pk}'
        self.item = ClothingItem.objects.create(
            owner_key=self.key, name='Black cotton T-shirt', category='Tops',
            subcategory='T-shirt', primary_color='Black', brand='Nike', size='M',
            image=b'test-image', purchase_price=1000,
        )
        self.foreign = ClothingItem.objects.create(
            owner_key='other-owner', name='Private item', category='Bottoms',
            subcategory='Jeans', primary_color='Blue', image=b'private',
        )

    def action(self, action, enabled='true', **extra):
        return self.client.post(reverse('wardrobe_action', args=[self.item.pk]), {'action': action, 'enabled': enabled, **extra})

    def test_search_and_combined_filters(self):
        response = self.client.get(reverse('wardrobe'), {'q': 'black nike', 'category': 'Tops', 'type': 'T-shirt', 'size': 'M'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.item.name)
        self.assertNotContains(response, self.foreign.name)
        self.assertNotContains(self.client.get(reverse('wardrobe'), {'brand': 'Adidas'}), self.item.name)

    def test_wear_dates_are_unique_and_reversible(self):
        past = (today() - timedelta(days=1)).isoformat()
        self.assertEqual(self.action('worn').status_code, 200)
        self.action('worn')
        self.action('worn', date=past)
        self.assertEqual(self.item.wear_events.count(), 2)
        self.action('worn', enabled='false')
        self.assertEqual(self.item.wear_events.count(), 1)
        self.assertEqual(self.item.wear_events.first().date.isoformat(), past)
        self.assertEqual(self.action('worn', date=(today() + timedelta(days=1)).isoformat()).status_code, 400)

    def test_favourite_and_laundry(self):
        self.action('favourite')
        self.action('laundry')
        self.item.refresh_from_db()
        self.assertTrue(self.item.favourite)
        self.assertTrue(self.item.in_laundry)
        self.assertContains(self.client.get(reverse('wardrobe'), {'state': 'laundry'}), self.item.name)
        self.action('laundry', enabled='false')
        self.item.refresh_from_db()
        self.assertFalse(self.item.in_laundry)

    def test_collection_management_and_ownership(self):
        response = self.client.post(reverse('wardrobe_collections'), {'action': 'create', 'name': 'Weekend'})
        self.assertEqual(response.status_code, 200)
        pk = response.json()['id']
        self.assertEqual(self.action('collection', collection=pk).status_code, 200)
        self.assertTrue(Collection.objects.get(pk=pk).items.filter(pk=self.item.pk).exists())
        foreign = Collection.objects.create(owner_key='other-owner', name='Private')
        self.assertEqual(self.action('collection', collection=foreign.pk).status_code, 404)
        self.assertEqual(self.client.post(reverse('wardrobe_collections'), {'action': 'delete', 'collection': pk}).status_code, 200)
        self.assertTrue(ClothingItem.objects.filter(pk=self.item.pk).exists())

    def test_item_access_is_private(self):
        self.assertEqual(self.client.get(reverse('wardrobe_detail', args=[self.item.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('wardrobe_detail', args=[self.foreign.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('wardrobe_action', args=[self.foreign.pk]), {'action': 'delete'}).status_code, 404)

    def test_edit_and_delete(self):
        response = self.client.post(reverse('wardrobe_edit', args=[self.item.pk]), {
            'name': 'Updated T-shirt', 'category': 'Tops', 'subcategory': 'T-shirt',
            'primary_color': 'Black', 'brand': 'Nike', 'size': 'L', 'purchase_price': '1200', 'currency': 'LKR',
        })
        self.assertEqual(response.status_code, 302)
        self.item.refresh_from_db()
        self.assertEqual(self.item.name, 'Updated T-shirt')
        self.assertEqual(self.item.size, 'L')
        self.action('worn')
        self.assertEqual(self.action('delete').status_code, 200)
        self.assertFalse(WearEvent.objects.filter(item_id=self.item.pk).exists())
