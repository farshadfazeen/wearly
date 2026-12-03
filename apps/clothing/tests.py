"""Exercise upload, validation, ownership and wardrobe integration."""
from django.conf import settings
from django.test import override_settings
from io import BytesIO
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse
from PIL import Image

from .models import ClothingItem


def image_file():
    buffer = BytesIO()
    Image.new('RGB', (40, 60), 'navy').save(buffer, 'PNG')
    return SimpleUploadedFile('shirt.png', buffer.getvalue(), content_type='image/png')


@override_settings(MIDDLEWARE=[entry for entry in settings.MIDDLEWARE if entry != "config.demo_access.DemoAccessMiddleware"])
class ClothingTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.client.get(reverse('add_clothing'))
        self.token = self.client.cookies['csrftoken'].value

    def upload(self, **changes):
        data = {
            'name': 'Navy T-shirt', 'category': 'Tops', 'subcategory': 'T-shirt',
            'primary_color': 'Navy', 'secondary_color': '', 'brand': '',
            'size': 'M', 'purchase_price': '1500.00', 'currency': 'LKR',
            'style': 'Casual', 'occasion': 'Everyday', 'image': image_file(),
        }
        data.update(changes)
        return self.client.post(reverse('save_clothing'), data, HTTP_X_CSRFTOKEN=self.token)

    def test_upload_and_wardrobe_are_private(self):
        response = self.upload()
        self.assertEqual(response.status_code, 201)
        item = ClothingItem.objects.get()
        self.assertEqual(item.style, 'Casual')
        self.assertContains(self.client.get(reverse('wardrobe')), 'Navy T-shirt')
        url = reverse('clothing_image', args=[item.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        other = Client()
        other.get(reverse('add_clothing'))
        self.assertNotContains(other.get(reverse('wardrobe')), 'Navy T-shirt')
        self.assertEqual(other.get(url).status_code, 404)

    def test_invalid_category_and_price(self):
        self.assertEqual(self.upload(category='Bottoms', purchase_price='-1').status_code, 400)
        self.assertEqual(ClothingItem.objects.count(), 0)

    @patch('apps.clothing.views.analyze')
    def test_processing_endpoint(self, analyze):
        analyze.return_value = (Image.new('RGBA', (40, 60), (0, 0, 100, 255)), {'name': 'Navy T-shirt'}, {'background': True, 'classification': True})
        response = self.client.post(reverse('process_clothing'), {'image': image_file(), 'guide': 'body'}, HTTP_X_CSRFTOKEN=self.token)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['image'])
        self.assertEqual(response.json()['details']['name'], 'Navy T-shirt')
        self.assertEqual(analyze.call_args.args[1], 'body')
