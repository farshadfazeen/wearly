from django.http import FileResponse, JsonResponse
from django.conf import settings
from django.templatetags.static import static
from django.views.decorators.http import require_GET

@require_GET
def manifest(request):
    return JsonResponse({'name': 'Wearly', 'short_name': 'Wearly', 'id': '/', 'start_url': '/', 'scope': '/',
                         'display': 'standalone', 'orientation': 'portrait-primary', 'background_color': '#FEFEFE', 'theme_color': '#F24A08',
                         'icons': [{'src': static(f'branding/icon-{size}.png'), 'sizes': f'{size}x{size}', 'type': 'image/png', 'purpose': 'any'} for size in (192, 512)]}, content_type='application/manifest+json')

@require_GET
def worker(request):
    response = FileResponse((settings.BASE_DIR / 'static/js/service-worker.js').open('rb'), content_type='application/javascript')
    response['Cache-Control'] = 'no-cache'
    response['Service-Worker-Allowed'] = '/'
    return response
