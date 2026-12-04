"""Private profile, saved content, avatar customization and preferences."""
import re
import secrets

from django.contrib import messages
from django.core import signing
from django.db.models import Prefetch, Sum
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from django.conf import settings
from allauth.socialaccount.models import SocialAccount
from config.guest_access import guest_signed_in

from .character import CHOICES, EYES, HAIR, SKINS, character_context
from .models import ClothingItem, Collection, Outfit, OutfitPlan, PersonalProfile, WearEvent
from .views import COOKIE, SALT, owner_key

CURRENCIES = ('LKR', 'USD', 'GBP', 'EUR', 'INR', 'AUD', 'CAD')
TABS = ('pieces', 'favourites', 'collections', 'settings')


def garments(key):
    return ClothingItem.objects.filter(owner_key=key).defer('image') if key else ClothingItem.objects.none()


def saved_outfits(key):
    return Outfit.objects.filter(owner_key=key).prefetch_related(Prefetch('items', queryset=garments(key))) if key else Outfit.objects.none()


def private(response):
    response['Cache-Control'] = 'private, no-store'
    return response


def destination(tab='pieces'):
    return redirect(reverse('profile') + '?tab=' + tab)


@require_http_methods(["GET", "POST"])
@ensure_csrf_cookie
def profile_view(request):
    if request.method == "POST":
        action = request.POST.get("action")
        if action in ("studio_save", "studio_portrait"):
            from .studio import studio_action
            return studio_action(request)
        if action in ("create", "rename", "delete"):
            from .wardrobe_views import collection_view
            return collection_view(request)
        return profile_action(request)
    key = owner_key(request)
    tab = request.GET.get('tab', 'pieces')
    tab = tab if tab in TABS else 'pieces'
    items = garments(key)
    outfits = saved_outfits(key)
    context = character_context(key)
    profile = context['character_profile']
    totals = list(items.exclude(purchase_price__isnull=True).values('currency').annotate(total=Sum('purchase_price')).order_by('currency'))
    totals.sort(key=lambda row: row['currency'] != profile.currency)
    collections = Collection.objects.filter(owner_key=key).prefetch_related(Prefetch('items', queryset=items)) if key else Collection.objects.none()
    google = SocialAccount.objects.filter(user=request.user, provider='google').first() if request.user.is_authenticated else None
    google_email = (google.extra_data.get('email') or request.user.email) if google else ''
    # wearly-plus-v1: derive statistics from this wardrobe's recorded activity.
    from datetime import timedelta
    from .wardrobe_views import today
    wear_dates = set(WearEvent.objects.filter(item__owner_key=key).values_list('date', flat=True)) if key else set()
    day = today()
    if day not in wear_dates:
        day -= timedelta(days=1)
    wear_streak = 0
    while day in wear_dates:
        wear_streak += 1
        day -= timedelta(days=1)
    response = render(request, 'clothing/profile/index.html', {**context, 'profile': profile, 'tab': tab,
        'plus_laundry_count': items.filter(in_laundry=True).count(), 'plus_wear_streak': wear_streak,
        'pieces': items, 'piece_count': items.count(), 'outfit_count': outfits.count(), 'totals': totals,
        'wear_count': WearEvent.objects.filter(item__owner_key=key).count() if key else 0,
        'favourite_items': items.filter(favourite=True), 'favourite_outfits': outfits.filter(favourite=True),
        'collections': collections, 'outfits': outfits, 'choices': CHOICES, 'skins': SKINS, 'hair_colors': HAIR,
        'eye_colors': EYES, 'currencies': CURRENCIES, 'is_guest': guest_signed_in(request),
        'google_connected': bool(google), 'google_email': google_email,
        'google_available': bool(settings.WEARLY_GOOGLE_ENABLED and settings.SOCIALACCOUNT_PROVIDERS.get('google'))})
    if not key:
        response.set_cookie(COOKIE, signing.dumps(secrets.token_urlsafe(32), salt=SALT), max_age=31536000,
                            httponly=True, secure=request.is_secure(), samesite='Lax')
    return private(response)


@require_POST
def profile_action(request):
    key = owner_key(request)
    if not key:
        return destination()
    action = request.POST.get('action')
    if action == 'details':
        name = request.POST.get('display_name', '').strip()
        username = request.POST.get('username', '').strip().lstrip('@')
        bio = request.POST.get('bio', '').strip()
        if len(name) > 60 or len(bio) > 180 or (username and not re.fullmatch(r'[A-Za-z0-9_.]{1,30}', username)):
            messages.error(request, 'Check your name, username and bio.')
            return destination()
        PersonalProfile.objects.update_or_create(owner_key=key, defaults={'display_name': name, 'username': username, 'bio': bio})
    elif action == 'avatar':
        wants_json = request.headers.get('Accept') == 'application/json'  # wearly-v4-json
        values = {field: request.POST.get(field) for field in CHOICES}
        if any(value not in CHOICES[field] for field, value in values.items()):
            if wants_json:
                return JsonResponse({'error': 'Choose valid character options.'}, status=400)
            messages.error(request, 'Choose valid character options.')
            return destination()
        PersonalProfile.objects.update_or_create(owner_key=key, defaults=values)
        if wants_json:
            return private(JsonResponse({'saved': True}))
    elif action == 'settings':
        currency = request.POST.get('currency')
        if currency not in CURRENCIES:
            messages.error(request, 'Choose a supported currency.')
        else:
            PersonalProfile.objects.update_or_create(owner_key=key, defaults={'currency': currency})
            messages.success(request, 'Preferences saved.')
        return destination('settings')
    elif action == 'reset_avatar':
        defaults = PersonalProfile()
        PersonalProfile.objects.update_or_create(owner_key=key, defaults={**{field: getattr(defaults, field) for field in CHOICES}, 'studio_state': {}})
        return destination('settings')
    else:
        return JsonResponse({'error': 'Unknown action.'}, status=400)
    return destination()


@require_GET
def profile_export(request):
    key = owner_key(request)
    profile = PersonalProfile.objects.filter(owner_key=key).values('display_name', 'username', 'bio', 'skin', 'hair_color', 'hair_style', 'face', 'eyes', 'beard', 'glasses', 'eye_shape', 'mouth', 'headphones', 'currency').first() if key else None
    items = list(garments(key).values('id', 'name', 'category', 'subcategory', 'primary_color', 'secondary_color', 'brand', 'size', 'material', 'purchase_price', 'currency', 'purchase_date', 'notes', 'style', 'occasion', 'favourite', 'in_laundry', 'created_at'))
    outfits = [{'id': outfit.pk, 'name': outfit.name, 'items': [str(item.pk) for item in outfit.items.all()], 'favourite': outfit.favourite, 'occasion': outfit.occasion, 'style': outfit.style, 'weather': outfit.weather} for outfit in saved_outfits(key)]
    collections = [{'name': group.name, 'items': list(garments(key).filter(collections=group).values_list('pk', flat=True))} for group in Collection.objects.filter(owner_key=key)] if key else []
    payload = {'profile': profile, 'clothing': items, 'outfits': outfits, 'collections': collections,
               'wear_history': list(WearEvent.objects.filter(item__owner_key=key).values('item_id', 'date')) if key else [],
               'calendar': list(OutfitPlan.objects.filter(outfit__owner_key=key).values('outfit_id', 'date', 'worn')) if key else []}
    response = JsonResponse(payload, json_dumps_params={'indent': 2})
    response['Content-Disposition'] = 'attachment; filename="wearly-data.json"'
    return private(response)


@require_GET
def today_character(request):
    return private(render(request, 'clothing/profile/character_fragment.html', character_context(owner_key(request))))
