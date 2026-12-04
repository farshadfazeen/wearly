from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.db import transaction
from apps.clothing.models import PersonalProfile
from .guest_access import guest_owner


class WearlySocialAdapter(DefaultSocialAccountAdapter):
    @transaction.atomic
    def save_user(self, request, sociallogin, form=None):
        user = super().save_user(request, sociallogin, form)
        name = (user.get_full_name() or user.email.split('@')[0] or user.username)[:60]
        if not guest_owner(request):
            PersonalProfile.objects.get_or_create(owner_key=f'user:{user.pk}', defaults={'display_name': name})
        return user
