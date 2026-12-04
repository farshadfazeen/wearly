"""Wardrobe browsing, garment state and personal collections."""
import secrets
from datetime import date
from decimal import Decimal, InvalidOperation

from django.core import signing
from django.db import transaction
from django.db.models import Count, Exists, Max, OuterRef, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .catalog import CATEGORIES
from .models import ClothingItem, Collection, WearEvent
from .views import COOKIE, SALT, owner_key
from .wardrobe_forms import MEN_TYPES, WardrobeEditForm

TABS = [('All', '', ''), ('T-shirts', '', 'T-shirt'), ('Shirts', '', 'Shirt'), ('Polo shirts', '', 'Polo shirt'), ('Bottoms', 'Bottoms', ''), ('Hoodies', '', 'Hoodie'), ('Outerwear', 'Outerwear', ''), ('Footwear', 'Footwear', ''), ('Accessories', 'Accessories', ''), ('Bags', 'Bags', ''), ('Formal', '', 'Suit'), ('Other', 'Other', '')]


def owned(request):
    key = owner_key(request)
    return ClothingItem.objects.filter(owner_key=key) if key else ClothingItem.objects.none()


def collections_for(request):
    key = owner_key(request)
    return Collection.objects.filter(owner_key=key) if key else Collection.objects.none()


def today():
    # Use Django's configured local time zone for calendar records.
    return timezone.localdate() if timezone.is_aware(timezone.now()) else timezone.now().date()


def with_stats(queryset):
    return queryset.defer('image').annotate(
        wear_count=Count('wear_events', distinct=True),
        last_worn=Max('wear_events__date'),
        worn_today=Exists(WearEvent.objects.filter(item_id=OuterRef('pk'), date=today())),
    )


def private_page(request, template, context):
    response = render(request, template, context)
    response['Cache-Control'] = 'private, no-store'
    return response


def options(queryset, field):
    return list(queryset.exclude(**{field: ''}).order_by(field).values_list(field, flat=True).distinct())


@require_http_methods(["GET", "POST"])
@ensure_csrf_cookie
def wardrobe_view(request):
    if request.method == "POST":
        return collection_view(request)
    base = owned(request)
    params = request.GET
    q = params.get('q', '').strip()[:150]
    category = params.get('category', '')
    subtype = params.get('type', '')
    color = params.get('color', '')
    brand = params.get('brand', '')
    size = params.get('size', '')
    material = params.get('material', '')
    state = params.get('state', '')
    sort = params.get('sort', 'newest')
    collection = params.get('collection', '')
    currency = params.get('currency', '')
    low, high = params.get('min_price', ''), params.get('max_price', '')
    items = base
    for token in q.split()[:10]:
        items = items.filter(Q(name__icontains=token) | Q(category__icontains=token) | Q(subcategory__icontains=token) | Q(brand__icontains=token) | Q(primary_color__icontains=token) | Q(secondary_color__icontains=token) | Q(size__icontains=token) | Q(material__icontains=token))
    for field, value in [('category', category), ('subcategory', subtype), ('brand', brand), ('size', size), ('material', material), ('currency', currency)]:
        if value:
            items = items.filter(**{field + '__iexact': value})
    if color:
        items = items.filter(Q(primary_color__iexact=color) | Q(secondary_color__iexact=color))
    if state == 'laundry':
        items = items.filter(in_laundry=True)
    elif state == 'ready':
        items = items.filter(in_laundry=False)
    elif state == 'favourites':
        items = items.filter(favourite=True)
    elif state == 'worn':
        items = items.filter(Exists(WearEvent.objects.filter(item_id=OuterRef('pk'), date=today())))
    selected_collection = None
    if collection:
        try:
            selected_collection = collections_for(request).filter(pk=int(collection)).first()
        except (ValueError, OverflowError):
            pass
        items = items.filter(collections=selected_collection) if selected_collection else items.none()
    price_error = ''
    if low or high:
        try:
            bounds = [Decimal(v) if v else None for v in (low, high)]
            if not currency or any(v is not None and (not v.is_finite() or v < 0 or v > Decimal('9999999999.99')) for v in bounds) or (all(v is not None for v in bounds) and bounds[0] > bounds[1]):
                raise InvalidOperation
            if bounds[0] is not None:
                items = items.filter(purchase_price__gte=bounds[0])
            if bounds[1] is not None:
                items = items.filter(purchase_price__lte=bounds[1])
        except (InvalidOperation, ValueError):
            price_error = 'Choose a currency and a valid price range.'
            items = items.none()
    ordering = {'newest': '-created_at', 'oldest': 'created_at', 'name': 'name', 'most': '-wear_count', 'least': 'wear_count'}
    items = with_stats(items).order_by(ordering.get(sort, '-created_at'), 'pk')
    tabs = []
    for label, cat, typ in TABS:
        query = params.copy()
        query.pop('category', None)
        query.pop('type', None)
        if cat:
            query['category'] = cat
        if typ:
            query['type'] = typ
        tabs.append({'label': label, 'query': query.urlencode(), 'active': category == cat and subtype == typ})
    fields = ('primary_color', 'secondary_color', 'brand', 'size', 'material', 'currency', 'in_laundry')
    rows = list(base.order_by().values(*fields))
    choices = {field: sorted({row[field] for row in rows if row[field]}) for field in fields[:-1]}
    colors = sorted(set(choices['primary_color'] + choices['secondary_color']))
    response = private_page(request, 'clothing/saved.html', {
        'items': items, 'total': len(rows), 'laundry_count': sum(row['in_laundry'] for row in rows),
        'tabs': tabs, 'collections': collections_for(request).annotate(item_count=Count('items', filter=Q(items__owner_key=owner_key(request)))),
        'selected_collection': selected_collection, 'q': q, 'category': category, 'subtype': subtype,
        'color': color, 'brand': brand, 'size': size, 'material': material, 'state': state, 'sort': sort,
        'collection': collection, 'currency': currency, 'low': low, 'high': high, 'price_error': price_error,
        'categories': MEN_TYPES, 'colors': colors, 'brands': choices['brand'], 'sizes': choices['size'],
        'materials': choices['material'], 'currencies': choices['currency'], 'current_date': today(),
        'filtered': bool(q or category or subtype or color or brand or size or material or state or collection or currency or low or high),
    })

    if not owner_key(request):
        response.set_cookie(COOKIE, signing.dumps(secrets.token_urlsafe(32), salt=SALT), max_age=60 * 60 * 24 * 365, httponly=True, secure=request.is_secure(), samesite='Lax')
    return response


@require_GET
@ensure_csrf_cookie
def detail_view(request, item_id):
    item = get_object_or_404(with_stats(owned(request)), pk=item_id)
    all_collections = collections_for(request)
    memberships = set(item.collections.filter(owner_key=owner_key(request)).values_list('pk', flat=True))
    cost = item.purchase_price / item.wear_count if item.purchase_price is not None and item.wear_count else None
    return private_page(request, 'clothing/wardrobe_detail.html', {
        'item': item, 'collections': all_collections, 'memberships': memberships,
        'history': item.wear_events.all(), 'current_date': today(), 'cost_per_wear': cost,
    })


@require_http_methods(['GET', 'POST'])
def edit_view(request, item_id):
    item = get_object_or_404(owned(request).defer('image'), pk=item_id)
    form = WardrobeEditForm(request.POST if request.method == 'POST' else None, instance=item)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('wardrobe_detail', item_id=item.id)
    return private_page(request, 'clothing/wardrobe_edit.html', {'item': item, 'form': form, 'catalog': CATEGORIES})


@require_POST
@transaction.atomic
def action_view(request, item_id):
    item = get_object_or_404(owned(request).select_for_update().defer('image'), pk=item_id)
    action = request.POST.get('action')
    enabled = request.POST.get('enabled') == 'true'
    if action in ('favourite', 'laundry'):
        field = 'favourite' if action == 'favourite' else 'in_laundry'
        setattr(item, field, enabled)
        item.save(update_fields=[field])
    elif action == 'worn':
        try:
            day = date.fromisoformat(request.POST.get('date') or today().isoformat())
        except ValueError:
            return JsonResponse({'error': 'Choose a valid date.'}, status=400)
        if day > today():
            return JsonResponse({'error': 'Choose today or an earlier date.'}, status=400)
        if enabled:
            WearEvent.objects.get_or_create(item=item, date=day)
        else:
            WearEvent.objects.filter(item=item, date=day).delete()
    elif action == 'collection':
        try:
            group = get_object_or_404(collections_for(request), pk=int(request.POST.get('collection', '')))
        except (ValueError, OverflowError):
            return JsonResponse({'error': 'Choose a collection.'}, status=400)
        if enabled:
            group.items.add(item)
        else:
            group.items.remove(item)
    elif action == 'delete':
        item.delete()
        return JsonResponse({'deleted': True})
    else:
        return JsonResponse({'error': 'This action is not available.'}, status=400)
    return JsonResponse({'favourite': item.favourite, 'in_laundry': item.in_laundry, 'worn_today': item.wear_events.filter(date=today()).exists(), 'wear_count': item.wear_events.count()})


@require_POST
@transaction.atomic
def _collection_mutation(request):
    key = owner_key(request)
    if not key:
        return JsonResponse({'error': 'Add your first clothing item to get started.'}, status=403)
    action = request.POST.get('action', 'create')
    name = request.POST.get('name', '').strip()
    if action == 'create':
        if not name or len(name) > 80:
            return JsonResponse({'error': 'Enter a collection name of up to 80 characters.'}, status=400)
        group, created = Collection.objects.get_or_create(owner_key=key, name=name)
        if not created:
            return JsonResponse({'error': 'A collection with this name already exists.'}, status=400)
    else:
        try:
            group = get_object_or_404(collections_for(request), pk=int(request.POST.get('collection', '')))
        except (ValueError, OverflowError):
            return JsonResponse({'error': 'Choose a collection.'}, status=400)
        if action == 'delete':
            group.delete()
            return JsonResponse({'deleted': True})
        if action != 'rename' or not name or len(name) > 80:
            return JsonResponse({'error': 'Enter a collection name of up to 80 characters.'}, status=400)
        if collections_for(request).exclude(pk=group.pk).filter(name=name).exists():
            return JsonResponse({'error': 'A collection with this name already exists.'}, status=400)
        group.name = name
        group.save(update_fields=['name'])
    return JsonResponse({'id': group.pk, 'name': group.name})


# wearly-native-collection-create
@require_POST
def collection_view(request):
    if request.POST.get('collection_form') != 'native' or request.POST.get('action') != 'create':
        return _collection_mutation(request)

    import json
    from django.contrib import messages
    from django.urls import reverse

    result = _collection_mutation(request)
    data = json.loads(result.content)
    if result.status_code == 200 and data.get('id'):
        messages.success(request, 'Collection created successfully.')
    else:
        messages.error(request, data.get('error', 'Could not create collection.'))
    route = request.resolver_match.url_name
    if route == 'profile':
        return redirect(reverse('profile') + '?tab=collections')
    return redirect(reverse('wardrobe') + '?show_collections=1')
