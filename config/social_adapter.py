from allauth.account.adapter import DefaultAccountAdapter
from django.conf import settings
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.db import transaction
from apps.clothing.models import PersonalProfile
from .guest_access import guest_owner


class WearlySocialAdapter(DefaultSocialAccountAdapter):
    def is_open_for_signup(self, request, sociallogin):
        return bool(settings.WEARLY_GOOGLE_ENABLED and sociallogin.account.provider == "google")

    @transaction.atomic
    def save_user(self, request, sociallogin, form=None):
        user = super().save_user(request, sociallogin, form)
        name = (user.get_full_name() or user.email.split('@')[0] or user.username)[:60]
        if not guest_owner(request):
            PersonalProfile.objects.get_or_create(owner_key=f'user:{user.pk}', defaults={'display_name': name})
        return user


class WearlyAccountAdapter(DefaultAccountAdapter):
    def is_open_for_signup(self, request):
        # Normal registration uses the Wearly form; allow configured Google signup.
        return False
