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

    def test_login_with_case_insensitive_email(self):
        user = get_user_model().objects.create_user(username='examplehandle', email='first@example.com', password='Test-only-Password!47')
        result = self.client.post(reverse('login'), {'username': 'FIRST@example.com', 'password': 'Test-only-Password!47'})
        self.assertRedirects(result, reverse('home'))
        self.assertEqual(self.client.session['_auth_user_id'], str(user.pk))

    def test_mobile_forms_render_without_javascript(self):
        for route in ('login', 'register', 'reset_password'):
            response = self.client.get(reverse(route), HTTP_USER_AGENT='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)')
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'csrfmiddlewaretoken')
            self.assertContains(response, f'action="{reverse(route)}"')

    @override_settings(SOCIALACCOUNT_PROVIDERS={})
    def test_unconfigured_providers_hidden(self):
        self.assertNotContains(self.client.get(reverse('login')), 'Continue with Google')

    @override_settings(SOCIALACCOUNT_PROVIDERS={'google': {'APPS': [{'client_id': 'test-id', 'secret': 'test-secret', 'key': ''}]}})
    def test_google_button_uses_post(self):
        response = self.client.get(reverse('login'))
        self.assertContains(response, 'Continue with Google')
        self.assertContains(response, 'action="/accounts/google/login/"')

    def test_password_reset_complete_flow(self):
        import re
        user = get_user_model().objects.create_user(username='reset@example.com', email='reset@example.com', password='Test-only-Password!47')
        self.client.post(reverse('reset_password'), {'email': user.email})
        link = re.search(r'/reset-password/[^\s]+', mail.outbox[-1].body).group(0)
        response = self.client.get(link, follow=True)
        self.assertContains(response, 'New password.')
        confirm_url = response.redirect_chain[-1][0]
        response = self.client.post(confirm_url, {'new_password1': 'A-different-Password!68', 'new_password2': 'A-different-Password!68'})
        self.assertRedirects(response, reverse('password_reset_complete'))
        user.refresh_from_db()
        self.assertTrue(user.check_password('A-different-Password!68'))
