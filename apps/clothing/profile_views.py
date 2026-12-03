"""Private profile, saved content, avatar customization and preferences."""
import re
import secrets

from django.contrib import messages
from django.core import signing
from django.db.models import Count, Prefetch, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .character import CHOICES, EYES, HAIR, SKINS, character_context, today_character_context
from .models import CharacterSelection, ClothingItem, Collection, Outfit, OutfitPlan, PersonalProfile, WearEvent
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


@require_GET
@ensure_csrf_cookie
def profile_view(request):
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
    response = render(request, 'clothing/profile/index.html', {**context, 'profile': profile, 'tab': tab,
        'pieces': items, 'piece_count': items.count(), 'outfit_count': outfits.count(), 'totals': totals,
        'wear_count': WearEvent.objects.filter(item__owner_key=key).count() if key else 0,
        'favourite_items': items.filter(favourite=True), 'favourite_outfits': outfits.filter(favourite=True),
        'collections': collections, 'outfits': outfits, 'choices': CHOICES, 'skins': SKINS, 'hair_colors': HAIR,
        'eye_colors': EYES, 'currencies': CURRENCIES})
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
        values = {field: request.POST.get(field) for field in CHOICES}
        if any(value not in CHOICES[field] for field, value in values.items()):
            messages.error(request, 'Choose valid character options.')
            return destination()
        PersonalProfile.objects.update_or_create(owner_key=key, defaults=values)
    elif action == 'apply':
        outfit_id = request.POST.get('outfit', '')
        if not outfit_id.isdigit() or len(outfit_id) > 18:
            messages.error(request, 'Choose a saved outfit.')
            return destination()
        outfit = get_object_or_404(saved_outfits(key), pk=outfit_id)
        if not garments(key).filter(outfits=outfit).exists():
            messages.error(request, 'Add clothes to this outfit first.')
            return destination()
        CharacterSelection.objects.update_or_create(owner_key=key, defaults={'outfit': outfit})
    elif action == 'clear_outfit':
        CharacterSelection.objects.filter(owner_key=key).delete()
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
        PersonalProfile.objects.update_or_create(owner_key=key, defaults={field: getattr(defaults, field) for field in CHOICES})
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
    return private(render(request, 'clothing/profile/character_fragment.html', today_character_context(owner_key(request))))
