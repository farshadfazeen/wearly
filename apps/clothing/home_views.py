"""Personal dashboard, outfit recommendations and quick actions."""
import secrets
from datetime import timedelta
from uuid import UUID

from django.contrib import messages
from django.core import signing
from django.db import transaction
from django.db.models import Count, Prefetch
from django.shortcuts import redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .character import today_character_context
from .models import CharacterSelection, ClothingItem, Outfit, OutfitPlan, WearEvent
from .stylist import STYLES, WEATHER, generate
from .views import COOKIE, SALT, owner_key
from .wardrobe_views import today


def owned_items(key):
    return ClothingItem.objects.filter(owner_key=key).defer('image') if key else ClothingItem.objects.none()


def daily_streak(dates, day):
    dates = set(dates)
    cursor = day if day in dates else day - timedelta(days=1)
    streak = 0
    while cursor in dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def preferences(request, data):
    style = data.get('style', request.session.get('wearly_style', 'Casual'))
    weather = data.get('weather', request.session.get('wearly_weather', WEATHER[0]))
    return (style if style in STYLES else 'Casual', weather if weather in WEATHER else WEATHER[0])


def suggestions(key, style, weather, visual=False):
    if not key:
        return {'recommendations': [], 'visual_used': False}
    results, used = generate(key, 'Everyday', style, weather, use_visual=visual)
    return {'recommendations': results, 'visual_used': used}


def private(response):
    response['Cache-Control'] = 'private, no-store'
    return response


@require_GET
@ensure_csrf_cookie
def home_view(request):
    key = owner_key(request)
    day = today()
    items = owned_items(key)
    outfits = Outfit.objects.filter(owner_key=key) if key else Outfit.objects.none()
    plans = OutfitPlan.objects.filter(outfit__owner_key=key).select_related('outfit') if key else OutfitPlan.objects.none()
    wears = WearEvent.objects.filter(item__owner_key=key, date__lte=day) if key else WearEvent.objects.none()
    dates = wears.order_by().values_list('date', flat=True).distinct()
    avatar = today_character_context(key)
    selected = avatar['character_outfit']
    plan = plans.filter(date=day, outfit=selected).first() if selected else None
    style, weather = preferences(request, request.GET)
    recent = items[:8]
    unworn = items.filter(in_laundry=False, wear_events__isnull=True).distinct()[:6]
    favourites = items.filter(favourite=True, in_laundry=False)[:6]
    upcoming = plans.filter(date__gt=day).prefetch_related(Prefetch('outfit__items', queryset=items))[:5]
    response = render(request, 'clothing/home/index.html', {
        **avatar, **suggestions(key, style, weather), 'day': day, 'today_plan': plan,
        'piece_count': items.count(), 'outfit_count': outfits.count(), 'laundry_count': items.filter(in_laundry=True).count(),
        'week_count': wears.filter(date__gte=day-timedelta(days=6)).values('item_id').distinct().count(),
        'streak': daily_streak(dates, day), 'recent': recent, 'unworn': unworn, 'favourites': favourites,
        'upcoming': upcoming, 'upcoming_count': plans.filter(date__gt=day).count(),
        'style': style, 'weather': weather, 'styles': STYLES, 'weather_options': WEATHER,
    })
    if not key:
        response.set_cookie(COOKIE, signing.dumps(secrets.token_urlsafe(32), salt=SALT), max_age=31536000,
                            httponly=True, secure=request.is_secure(), samesite='Lax')
    return private(response)


@require_POST
def home_recommendations(request):
    style, weather = preferences(request, request.POST)
    request.session['wearly_style'] = style
    request.session['wearly_weather'] = weather
    context = suggestions(owner_key(request), style, weather, visual=request.POST.get('visual') == '1')
    return private(render(request, 'clothing/home/recommendations.html', {**context, 'style': style, 'weather': weather}))


@require_POST
def home_save_look(request):
    key = owner_key(request)
    style, weather = preferences(request, request.POST)
    try:
        ids = {UUID(value) for value in request.POST.getlist('items')}
    except (ValueError, TypeError):
        ids = set()
    action = request.POST.get('action')
    if not key or not 1 <= len(ids) <= 12 or action not in ('save', 'apply', 'today'):
        messages.error(request, 'Choose a valid outfit.')
        return redirect('home')
    with transaction.atomic():
        pieces = list(owned_items(key).filter(pk__in=ids, in_laundry=False))
        if len(pieces) != len(ids):
            messages.error(request, 'Some clothing is no longer available. Choose another look.')
            return redirect('home')
        outfit = next((look for look in Outfit.objects.filter(owner_key=key).annotate(total=Count('items')).filter(total=len(ids)).prefetch_related(Prefetch('items', queryset=owned_items(key))) if {piece.pk for piece in look.items.all()} == ids), None)
        if not outfit:
            outfit = Outfit.objects.create(owner_key=key, name=f'{style} look', style=style, occasion='Everyday', weather=weather)
            outfit.items.set(pieces)
        if action in ('apply', 'today'):
            CharacterSelection.objects.update_or_create(owner_key=key, defaults={'outfit': outfit})
        if action == 'today':
            # Preserve all existing scheduled looks and wear history.
            OutfitPlan.objects.get_or_create(outfit=outfit, date=today())
    messages.success(request, {'save': 'Outfit saved.', 'apply': 'Outfit saved and applied.', 'today': 'Outfit added to today’s calendar.'}[action])
    return redirect('home')
