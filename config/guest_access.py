"""Session-scoped guest access and ownership transfer."""
import secrets
import time

from django.contrib.auth import get_user_model, logout
from django.contrib.auth.signals import user_logged_in
from django.contrib import messages
from django.db import transaction
from django.dispatch import receiver
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST, require_http_methods

from apps.clothing.models import CharacterSelection, ClothingItem, Collection, Outfit, PersonalProfile

GUEST_KEY = 'wearly_guest_owner'
AUTH_TIME = 'wearly_auth_time'


def guest_owner(request):
    value = request.session.get(GUEST_KEY, '')
    return value if isinstance(value, str) and value.startswith('guest:') and len(value) == 49 else None


def guest_signed_in(request):
    return not request.user.is_authenticated and bool(guest_owner(request))


@require_POST
def start_guest(request):
    if request.user.is_authenticated:
        return redirect('home')
    if not guest_owner(request):
        request.session.cycle_key()
        request.session.pop('wearly_demo_access', None)
        request.session[GUEST_KEY] = 'guest:' + secrets.token_urlsafe(32)
    request.session.set_expiry(30 * 24 * 60 * 60)
    return redirect('home')


@transaction.atomic
def transfer_guest(source, user):
    target = f'user:{user.pk}'
    get_user_model().objects.select_for_update().get(pk=user.pk)
    guest = PersonalProfile.objects.select_for_update().filter(owner_key=source).first()
    ClothingItem.objects.filter(owner_key=source).update(owner_key=target)
    Outfit.objects.filter(owner_key=source).update(owner_key=target)
    for group in Collection.objects.filter(owner_key=source).order_by('pk'):
        existing = Collection.objects.filter(owner_key=target, name=group.name).first()
        if existing:
            existing.items.add(*group.items.values_list('pk', flat=True))
            group.delete()
        else:
            group.owner_key = target
            group.save(update_fields=['owner_key'])
    profile = PersonalProfile.objects.filter(owner_key=target).first()
    if guest is None:
        return
    if profile is None:
        guest.owner_key = target
        if not guest.display_name:
            guest.display_name = (user.get_full_name() or user.email.split('@')[0] or user.username)[:60]
        guest.save()
    else:
        for field in ('display_name', 'username', 'bio'):
            if not getattr(profile, field):
                setattr(profile, field, getattr(guest, field))
        profile.save()
        guest.delete()
    CharacterSelection.objects.filter(owner_key=source).delete()


@receiver(user_logged_in, dispatch_uid='wearly_guest_transfer_v1')
def after_login(sender, request, user, **kwargs):
    if request is None:
        return
    request.session[AUTH_TIME] = int(time.time())
    source = guest_owner(request)
    if source:
        legacy = PersonalProfile.objects.filter(owner_key=source).exists() or ClothingItem.objects.filter(owner_key=source).exists()
        if legacy:
            transfer_guest(source, user)
            messages.success(request, 'Your earlier guest wardrobe is now saved to your account.')
        request.session.pop(GUEST_KEY, None)


@require_http_methods(['GET', 'POST'])
def delete_account(request):
    if not request.user.is_authenticated or request.user.is_staff or request.user.is_superuser:
        return redirect('profile' if request.user.is_authenticated or guest_signed_in(request) else 'login')
    user = request.user
    error = ''
    recent = 0 <= time.time() - request.session.get(AUTH_TIME, 0) <= 600
    if request.method == 'POST':
        if request.POST.get('confirmation') != 'DELETE':
            error = 'Type DELETE to confirm.'
        elif user.has_usable_password() and not user.check_password(request.POST.get('password', '')):
            error = 'Incorrect password.'
        elif not user.has_usable_password() and not recent:
            error = 'For your security, log out and sign in with Google again before deleting your account.'
        else:
            key = f'user:{user.pk}'
            with transaction.atomic():
                get_user_model().objects.select_for_update().get(pk=user.pk)
                CharacterSelection.objects.filter(owner_key=key).delete()
                Collection.objects.filter(owner_key=key).delete()
                Outfit.objects.filter(owner_key=key).delete()
                ClothingItem.objects.filter(owner_key=key).delete()
                PersonalProfile.objects.filter(owner_key=key).delete()
                user.delete()
            logout(request)
            response = redirect('welcome')
            response.delete_cookie('wearly_draft_owner')
            return response
    response = render(request, 'accounts/delete_account.html', {'error': error, 'password_required': user.has_usable_password(), 'recent': recent}, status=400 if error else 200)
    response['Cache-Control'] = 'private, no-store'
    return response
