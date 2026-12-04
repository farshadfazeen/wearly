import base64
import hashlib
import secrets

from django.core import signing
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils.cache import get_conditional_response, patch_vary_headers
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .ai import OCCASIONS, STYLES, analyze
from .catalog import BRANDS, CATEGORIES, COLORS
from .forms import ClothingForm
from .imaging import decode_image, encode_image
from .models import ClothingItem

COOKIE = 'wearly_draft_owner'
SALT = 'wearly.clothing.owner.v1'


def owner_key(request):
    if getattr(request, 'user', None) is not None and request.user.is_authenticated:
        return f'user:{request.user.pk}'
    from config.guest_access import guest_owner
    guest = guest_owner(request)
    if guest:
        return guest
    from config.demo_access import demo_signed_in
    if not demo_signed_in(request):
        return None
    try:
        return signing.loads(request.COOKIES.get(COOKIE, ''), salt=SALT, max_age=60 * 60 * 24 * 365)
    except signing.BadSignature:
        return None


@require_GET
@ensure_csrf_cookie
def add_view(request):
    response = render(request, 'clothing/add.html', {'categories': CATEGORIES, 'colors': COLORS, 'brands': BRANDS, 'styles': STYLES, 'occasions': OCCASIONS, 'currencies': ['LKR', 'USD', 'GBP', 'EUR', 'INR', 'AUD', 'CAD']})
    if not owner_key(request):
        response.set_cookie(COOKIE, signing.dumps(secrets.token_urlsafe(32), salt=SALT), max_age=60 * 60 * 24 * 365, httponly=True, secure=request.is_secure(), samesite='Lax')
    response['Cache-Control'] = 'no-store'
    return response


@require_POST
def process_view(request):
    if not owner_key(request):
        return JsonResponse({'error': 'Refresh the page and try again.'}, status=403)
    try:
        image = decode_image(request.FILES.get('image'))
    except ValueError as exc:
        return JsonResponse({'error': str(exc)}, status=400)
    if settings.ON_VERCEL:
        return JsonResponse({'image': base64.b64encode(encode_image(image)).decode('ascii'), 'details': {}, 'status': {'background': False, 'classification': False}, 'mime': 'image/webp'})
    guide = request.POST.get('guide', '')
    output, details, status = analyze(image, guide if guide in ('body', 'legs') else '')
    return JsonResponse({'image': base64.b64encode(encode_image(output)).decode('ascii'), 'details': details, 'status': status, 'mime': 'image/webp'})


@require_POST
def save_view(request):
    owner = owner_key(request)
    if not owner:
        return JsonResponse({'error': 'Refresh the page and try again.'}, status=403)
    form = ClothingForm(request.POST)
    if not form.is_valid():
        return JsonResponse({'errors': form.errors.get_json_data()}, status=400)
    try:
        image = decode_image(request.FILES.get('image'))
    except ValueError as exc:
        return JsonResponse({'error': str(exc)}, status=400)
    item = form.save(commit=False)
    item.owner_key = owner
    item.image = encode_image(image)
    item.save()
    return JsonResponse({'id': str(item.id), 'name': item.name}, status=201)


@require_GET
def wardrobe_view(request):
    owner = owner_key(request)
    items = ClothingItem.objects.filter(owner_key=owner).defer('image') if owner else ClothingItem.objects.none()
    response = render(request, 'clothing/saved.html', {'items': items})
    response['Cache-Control'] = 'no-store'
    return response


@require_GET
def image_view(request, item_id):
    owner = owner_key(request)
    if not owner:
        from django.http import Http404
        raise Http404
    item = get_object_or_404(ClothingItem.objects.only('image'), id=item_id, owner_key=owner)
    data = bytes(item.image)
    mime = 'image/webp' if data[:4] == b'RIFF' and data[8:12] == b'WEBP' else 'image/png'
    etag = '"' + hashlib.sha256(data).hexdigest() + '"'
    response = HttpResponse(data, content_type=mime)
    response['ETag'] = etag
    response['Cache-Control'] = 'private, max-age=60, must-revalidate'
    response['X-Content-Type-Options'] = 'nosniff'
    patch_vary_headers(response, ['Cookie'])
    return get_conditional_response(request, etag=etag, response=response)
