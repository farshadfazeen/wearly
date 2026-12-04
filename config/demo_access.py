"""Local development access, never a production authentication backend."""
from ipaddress import ip_address
from secrets import compare_digest

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import redirect
from .guest_access import guest_signed_in

SESSION_KEY = 'wearly_demo_access'
APP_ROOTS = ('/home/', '/add/', '/wardrobe/', '/outfits/', '/profile/')


def local_demo(request):
    try:
        return settings.DEBUG and getattr(settings, 'WEARLY_DEMO_ENABLED', True) and ip_address(request.META.get('REMOTE_ADDR', '')).is_loopback
    except ValueError:
        return False


def demo_signed_in(request):
    return local_demo(request) and request.session.get(SESSION_KEY) is True


def valid_credentials(username, password):
    return compare_digest(username.encode('utf-8'), b'admin') and compare_digest(password.encode('utf-8'), b'123')


class DemoAccessMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path_info.startswith(APP_ROOTS):
            if not (request.user.is_authenticated or demo_signed_in(request) or guest_signed_in(request)):
                if request.method not in ('GET', 'HEAD'):
                    return JsonResponse({'error': 'Please log in again.'}, status=401)
                return redirect('login')
        response = self.get_response(request)
        if request.path_info.startswith(APP_ROOTS):
            if not request.path_info.startswith('/wardrobe/image/'):
                response['Cache-Control'] = 'private, no-store'
        return response
