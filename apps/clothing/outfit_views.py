"""Outfit creation, planning and character selection for a private wardrobe."""
import calendar
import secrets
from datetime import date, timedelta
from uuid import UUID

from django.contrib import messages
from django.core import signing
from django.db import transaction
from django.db.models import Prefetch
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .models import CharacterSelection, ClothingItem, Outfit, OutfitPlan, WearEvent
from .stylist import OCCASIONS, STYLES, WEATHER, generate
from .views import COOKIE, SALT, owner_key
from .wardrobe_views import today


def garments(key):
    return ClothingItem.objects.filter(owner_key=key).defer('image') if key else ClothingItem.objects.none()


def outfits(key):
    if not key:
        return Outfit.objects.none()
    return Outfit.objects.filter(owner_key=key).prefetch_related(Prefetch('items', queryset=garments(key)))


def page(request, template, context):
    response = render(request, 'clothing/outfits/' + template, {'today': today(), **context})
    response['Cache-Control'] = 'private, no-store'
    if not owner_key(request):
        response.set_cookie(COOKIE, signing.dumps(secrets.token_urlsafe(32), salt=SALT), max_age=31536000, httponly=True, secure=request.is_secure(), samesite='Lax')
    return response


def clean_choice(value, options):
    return value if value in options else ''


def parse_day(raw):
    try:
        value = date.fromisoformat(raw)
        if not 1900 <= value.year <= 2100:
            raise ValueError
        return value
    except (ValueError, TypeError):
        return None


def back_to_calendar(day):
    return redirect(reverse('outfit_calendar') + '?day=' + day.isoformat())


@require_GET
@ensure_csrf_cookie
def looks(request):
    key = owner_key(request)
    saved = outfits(key)
    current = None
    if request.GET.get('edit', '').isdigit():
        current = get_object_or_404(saved, pk=request.GET['edit'])
    active = CharacterSelection.objects.filter(owner_key=key).first() if key else None
    return page(request, 'looks.html', {
        'tab': 'looks', 'garments': garments(key), 'saved': saved,
        'current': current, 'chosen': list(current.items.values_list('pk', flat=True)) if current else [],
        'character_id': active.outfit_id if active else None,
        'occasions': OCCASIONS, 'styles': STYLES, 'weather_options': WEATHER,
    })


@require_POST
def save_outfit(request):
    key = owner_key(request)
    if not key:
        return redirect('outfits')
    destination = 'outfit_stylist' if request.POST.get('source') == 'stylist' else 'outfits'
    name = request.POST.get('name', '').strip()
    try:
        ids = {UUID(value) for value in request.POST.getlist('items')}
    except ValueError:
        ids = set()
    selected = list(garments(key).filter(pk__in=ids))
    if not name or len(name) > 100 or not 1 <= len(ids) <= 12 or len(selected) != len(ids):
        messages.error(request, 'Choose your clothing and enter an outfit name (up to 100 characters).')
        return redirect(destination)
    outfit_id = request.POST.get('outfit_id', '')
    with transaction.atomic():
        outfit = get_object_or_404(Outfit.objects.filter(owner_key=key), pk=outfit_id) if outfit_id.isdigit() else Outfit(owner_key=key)
        outfit.name = name
        outfit.occasion = clean_choice(request.POST.get('occasion'), OCCASIONS)
        outfit.style = clean_choice(request.POST.get('style'), STYLES)
        outfit.weather = clean_choice(request.POST.get('weather'), WEATHER)
        outfit.save()
        outfit.items.set(selected)
        if request.POST.get('apply') == '1':
            CharacterSelection.objects.update_or_create(owner_key=key, defaults={'outfit': outfit})
    messages.success(request, 'Outfit saved.')
    return redirect('outfits')


@require_POST
def outfit_action(request, outfit_id):
    key = owner_key(request)
    outfit = get_object_or_404(outfits(key), pk=outfit_id)
    action = request.POST.get('action')
    if action == 'delete':
        outfit.delete()
        messages.success(request, 'Outfit deleted.')
    elif action == 'favourite':
        Outfit.objects.filter(pk=outfit.pk).update(favourite=not outfit.favourite)
    elif action == 'apply':
        if not outfit.items.exists():
            messages.error(request, 'Add clothing to this outfit first.')
        else:
            CharacterSelection.objects.update_or_create(owner_key=key, defaults={'outfit': outfit})
            messages.success(request, 'Outfit selected for your character.')
    elif action == 'schedule':
        day = parse_day(request.POST.get('date'))
        if not day:
            messages.error(request, 'Select a valid date.')
            return redirect('outfits')
        if not outfit.items.exists():
            messages.error(request, 'Add clothing to this outfit first.')
            return redirect('outfits')
        OutfitPlan.objects.get_or_create(outfit=outfit, date=day)
        messages.success(request, 'Outfit added to your calendar.')
        return back_to_calendar(day)
    else:
        return JsonResponse({'error': 'Invalid action.'}, status=400)
    return redirect('outfits')


@require_http_methods(['GET', 'POST'])
@ensure_csrf_cookie
def calendar_view(request):
    key = owner_key(request)
    if request.method == 'POST':
        outfit_id = request.POST.get('outfit', '')
        if not outfit_id.isdigit() or request.POST.get('action') != 'schedule':
            messages.error(request, 'Choose a saved outfit.')
            return redirect('outfit_calendar')
        return outfit_action(request, int(outfit_id))
    day = parse_day(request.GET.get('day')) or today()
    first = day.replace(day=1)
    last = day.replace(day=calendar.monthrange(day.year, day.month)[1])
    prev = (first - timedelta(days=1)).replace(day=1)
    nxt = last + timedelta(days=1)
    plans = OutfitPlan.objects.filter(outfit__owner_key=key).select_related('outfit') if key else OutfitPlan.objects.none()
    wear = WearEvent.objects.filter(item__owner_key=key).select_related('item').defer('item__image') if key else WearEvent.objects.none()
    plan_days = set(plans.filter(date__range=(first, last)).values_list('date', flat=True))
    wear_days = set(wear.filter(date__range=(first, last)).values_list('date', flat=True))
    weeks = [[{'date': d, 'current': d.month == day.month, 'planned': d in plan_days, 'worn': d in wear_days} for d in week] for week in calendar.Calendar().monthdatescalendar(day.year, day.month)]
    return page(request, 'calendar.html', {'tab': 'calendar', 'selected_day': day, 'month': first,
        'previous': prev, 'next': nxt, 'weeks': weeks, 'saved': outfits(key),
        'day_plans': plans.filter(date=day).prefetch_related(Prefetch('outfit__items', queryset=garments(key))), 'day_wear': wear.filter(date=day),
        'today_plans': plans.filter(date=today()), 'upcoming': plans.filter(date__gt=today())[:15]})


@require_POST
def plan_action(request, plan_id):
    key = owner_key(request)
    plan = get_object_or_404(OutfitPlan, pk=plan_id, outfit__owner_key=key) if key else None
    if plan is None:
        raise Http404
    day = plan.date
    action = request.POST.get('action')
    if action == 'remove':
        plan.delete()
        messages.success(request, 'Schedule removed. Wear history is preserved.')
    elif action == 'reschedule':
        new = parse_day(request.POST.get('date'))
        if not new or plan.worn:
            messages.error(request, 'Choose a valid date for an unworn outfit.')
        elif OutfitPlan.objects.filter(outfit=plan.outfit, date=new).exclude(pk=plan.pk).exists():
            messages.error(request, 'This outfit is already scheduled for that date.')
        else:
            plan.date = new
            plan.save(update_fields=['date'])
            day = new
    elif action == 'worn':
        if day > today():
            messages.error(request, 'You can log wear on or after the scheduled date.')
        else:
            with transaction.atomic():
                items = list(garments(key).filter(outfits=plan.outfit))
                if not items:
                    messages.error(request, 'This outfit has no remaining clothing.')
                    return back_to_calendar(day)
                for item in items:
                    WearEvent.objects.get_or_create(item=item, date=day)
                plan.worn = True
                plan.save(update_fields=['worn'])
            messages.success(request, 'Outfit wear recorded.')
    else:
        return JsonResponse({'error': 'Invalid action.'}, status=400)
    return back_to_calendar(day)


@require_http_methods(['GET', 'POST'])
@ensure_csrf_cookie
def stylist(request):
    key = owner_key(request)
    data = request.POST if request.method == 'POST' else request.GET
    occasion = clean_choice(data.get('occasion'), OCCASIONS) or OCCASIONS[0]
    style = clean_choice(data.get('style'), STYLES) or STYLES[0]
    weather = clean_choice(data.get('weather'), WEATHER) or WEATHER[0]
    anchor = data.get('anchor', '')
    available = garments(key).filter(in_laundry=False)
    results, visual_used, error = [], False, ''
    generated = request.method == 'POST' and bool(key)
    if generated:
        if anchor and not any(str(pk) == anchor for pk in available.values_list('pk', flat=True)):
            error = 'Choose an available item from your wardrobe.'
        else:
            results, visual_used = generate(key, occasion, style, weather, anchor, data.get('visual') == '1')
            if not results:
                error = 'Add a matching top and bottom, or a complete suit, to create a look.'
    return page(request, 'stylist.html', {'tab': 'stylist', 'garments': available, 'occasions': OCCASIONS,
        'styles': STYLES, 'weather_options': WEATHER, 'occasion': occasion, 'style': style, 'weather': weather,
        'anchor': anchor, 'results': results, 'generated': generated, 'visual_used': visual_used, 'error': error})


@require_GET
def character_view(request):
    key = owner_key(request)
    selection = CharacterSelection.objects.filter(owner_key=key, outfit__owner_key=key).select_related('outfit').first() if key else None
    payload = {'outfit': None}
    if selection:
        payload['outfit'] = {'id': selection.outfit_id, 'name': selection.outfit.name, 'items': [
            {'id': str(item.pk), 'name': item.name, 'category': item.category, 'image': reverse('clothing_image', args=[item.pk])}
            for item in garments(key).filter(outfits=selection.outfit)]}
    response = JsonResponse(payload)
    response['Cache-Control'] = 'private, no-store'
    return response
