"""Private workspace access and guest preview restrictions."""
from django.http import JsonResponse
from django.conf import settings
from django.shortcuts import redirect
from .guest_access import guest_signed_in

SESSION_KEY = 'wearly_demo_access'
APP_ROOTS = ('/home/', '/add/', '/wardrobe/', '/outfits/', '/profile/')

def demo_signed_in(request):
    return False

def local_demo(request):
    return False

def valid_credentials(username, password):
    return False

class DemoAccessMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path_info.startswith(('/accounts/google/', '/accounts/github/', '/accounts/apple/')) and (not settings.WEARLY_GOOGLE_ENABLED or not request.path_info.startswith('/accounts/google/')):
            return redirect('login')
        app = request.path_info.startswith(APP_ROOTS)
        if app:
            guest = guest_signed_in(request)
            if not (request.user.is_authenticated or guest):
                if request.method not in ('GET', 'HEAD'):
                    return JsonResponse({'error': 'Please sign in.'}, status=401)
                return redirect('login')
            if guest:
                if request.path_info.startswith('/add/') or request.path_info == '/profile/export/' or request.method not in ('GET', 'HEAD'):
                    if request.method not in ('GET', 'HEAD') and request.headers.get('Accept', '').find('application/json') >= 0:
                        return JsonResponse({'error': 'Create an account to save your wardrobe.'}, status=403)
                    if request.method not in ('GET', 'HEAD') and request.path_info.startswith('/add/'):
                        return JsonResponse({'error': 'Create an account to upload clothing.'}, status=403)
                    if request.path_info == '/profile/delete-account/':
                        return redirect('profile')
                    return redirect('register')
        response = self.get_response(request)
        if app and not request.path_info.startswith('/wardrobe/image/'):
            response['Cache-Control'] = 'private, no-store'
        return response
