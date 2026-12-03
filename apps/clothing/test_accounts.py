from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.core import mail

from .models import ClothingItem
from .views import owner_key


@override_settings(WEARLY_DEMO_ENABLED=False, EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class AccountTests(TestCase):
    def test_register_login_and_isolation(self):
        response = self.client.post(reverse('register'), {
            'full_name': 'Example User', 'email': 'first@example.com',
            'password': 'Test-only-Password!47', 'confirm_password': 'Test-only-Password!47',
        })
        self.assertRedirects(response, reverse('home'))
        user = get_user_model().objects.get(username='first@example.com')
        self.assertTrue(user.check_password('Test-only-Password!47'))
        ClothingItem.objects.create(owner_key=f'user:{user.pk}', name='Private shirt', category='Tops', primary_color='Black', image=b'test')
        self.assertContains(self.client.get(reverse('wardrobe')), 'Private shirt')
        self.client.post(reverse('logout'))
        self.assertRedirects(self.client.get(reverse('wardrobe')), reverse('login'))
        other = get_user_model().objects.create_user(username='second@example.com', email='second@example.com', password='Another-test!47')
        self.client.force_login(other)
        self.assertNotContains(self.client.get(reverse('wardrobe')), 'Private shirt')

    def test_reset_sends_link(self):
        get_user_model().objects.create_user(username='first@example.com', email='first@example.com', password='Test-only-Password!47')
        self.assertEqual(self.client.post(reverse('reset_password'), {'email': 'first@example.com'}).status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/reset-password/', mail.outbox[0].body)

    def test_demo_disabled(self):
        self.assertEqual(self.client.post(reverse('login'), {'username': 'admin', 'password': '123'}).status_code, 400)
