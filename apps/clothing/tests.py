from django.contrib.auth import get_user_model
"""Exercise upload, validation, ownership and wardrobe integration."""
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


@override_settings(WEARLY_DEMO_ENABLED=False)
class ClothingTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        user = get_user_model().objects.create_user(username='upload_owner', password='Test-only-Password!47')
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse('add_clothing')).status_code, 200)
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
        self.assertEqual(other.post(reverse('start_guest')).status_code, 302)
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

    def test_compressed_image_and_private_revalidation(self):
        self.assertEqual(self.upload().status_code, 201)
        item = ClothingItem.objects.get()
        url = reverse('clothing_image', args=[item.pk])
        response = self.client.get(url)
        self.assertEqual(response['Content-Type'], 'image/webp')
        self.assertIn('private', response['Cache-Control'])
        self.assertIn('max-age=60', response['Cache-Control'])
        self.assertIn('Cookie', response['Vary'])
        self.assertEqual(Image.open(BytesIO(response.content)).format, 'WEBP')
        etag = response['ETag']
        self.assertEqual(self.client.get(url, HTTP_IF_NONE_MATCH=etag).status_code, 304)
        other = Client()
        self.assertEqual(other.post(reverse('start_guest')).status_code, 302)
        self.assertEqual(other.get(url, HTTP_IF_NONE_MATCH=etag).status_code, 404)
        item.image = image_file().read()
        item.save(update_fields=['image'])
        previous = self.client.get(url, HTTP_IF_NONE_MATCH=etag)
        self.assertEqual(previous.status_code, 200)
        self.assertEqual(previous['Content-Type'], 'image/png')

    def test_unauthenticated_upload_rejected(self):
        other = Client()
        self.assertEqual(other.post(reverse('save_clothing'), {'image': image_file()}).status_code, 401)
        self.assertFalse(ClothingItem.objects.exists())
