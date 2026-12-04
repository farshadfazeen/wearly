"""Application entry and account access."""
import logging
import re
import secrets
from functools import lru_cache
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.hashers import make_password, check_password
from django.contrib import messages
from django.urls import reverse

from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.forms import PasswordResetForm
from allauth.account.models import EmailAddress
from django.db.models import Q
from django.contrib.auth.password_validation import validate_password
from django.contrib.staticfiles import finders
from django.conf import settings
from django.core.cache import cache
from hashlib import sha256
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.clothing.models import PersonalProfile, AccountRecovery
from .guest_access import guest_owner, guest_signed_in


logger = logging.getLogger(__name__)
STYLE_MAP = {'casual': 'Casual', 'minimalist': 'Minimalist', 'streetwear': 'Streetwear',
             'smart casual': 'Smart casual', 'smart-casual': 'Smart casual', 'formal': 'Formal', 'sportswear': 'Sportswear'}
ARTWORK = {
    'wardrobe_art': 'images/Modern Orange Wardrobe Collection.png',
    'stylist_art': 'images/Urban Orange Fashion Duo.png',
    'poster_art': 'images/Modern Fashion App Poster.png',
    'login_image': 'images/Golden Rimlight Silhouette in Orange Haze.png',
    'register_image': 'images/Orange Rim-Lit Hooded Silhouette.png',
    'reset_image': 'images/reset-password.png',
}


@lru_cache(maxsize=1)
def artwork():
    return {key: (path.rsplit('.', 1)[0] + '.webp' if finders.find(path.rsplit('.', 1)[0] + '.webp') else path if finders.find(path) else '') for key, path in ARTWORK.items()}


def signed_in(request):
    return request.user.is_authenticated


@require_GET
def splash_view(request):
    if request.COOKIES.get('wearly_onboarded') == '1' or request.COOKIES.get(settings.SESSION_COOKIE_NAME):
        return start_view(request)
    return render(request, 'onboarding/splash.html')


@require_GET
def start_view(request):
    if signed_in(request) or guest_signed_in(request):
        return redirect('character_setup' if request.user.is_authenticated and request.session.get('wearly_character_setup') else 'home')
    return redirect('login' if request.COOKIES.get('wearly_onboarded') == '1' else 'onboarding')


@require_GET
def onboarding_view(request):
    return render(request, 'onboarding/intro.html', artwork())


def remember_style(request):
    request.session['wearly_style'] = STYLE_MAP.get(request.POST.get('preferred_style', '').lower(), 'Casual')
    request.session.set_expiry(1209600 if request.POST.get('remember') == '1' else 0)


def new_recovery_code(user):
    code = secrets.token_urlsafe(24)
    AccountRecovery.objects.update_or_create(user=user, defaults={'code_hash': make_password(code)})
    return code


def register_account(request):
    name = request.POST.get('full_name', '').strip()
    username = request.POST.get('username', '').strip().lower()
    password = request.POST.get('password', '')
    if not re.fullmatch(r'[a-z0-9_.]{3,30}', username) or len(name) > 60 or username == 'admin':
        raise ValidationError('Choose a username of 3 to 30 letters, numbers, dots or underscores.')
    if not 8 <= len(password) <= 128:
        raise ValidationError('Use a password of at least 8 characters.')
    if password != request.POST.get('confirm_password'):
        raise ValidationError('Passwords do not match.')
    User = get_user_model()
    candidate = User(username=username, first_name=name or username)
    validate_password(password, candidate)
    try:
        with transaction.atomic():
            if User.objects.filter(username__iexact=username).exists():
                raise ValidationError('That username is unavailable. Choose another.')
            candidate.set_password(password)
            candidate.save(force_insert=True)
            code = new_recovery_code(candidate)
    except IntegrityError as exc:
        raise ValidationError('That username is unavailable. Choose another.') from exc
    login(request, candidate, backend='django.contrib.auth.backends.ModelBackend')
    PersonalProfile.objects.get_or_create(owner_key=f'user:{candidate.pk}', defaults={'display_name': name or username, 'username': username})
    request.session['wearly_recovery_once'] = code
    request.session['wearly_character_setup'] = True
    remember_style(request)
    request.session.set_expiry(1209600)


def reset_account(request):
    username = request.POST.get('username', '').strip()
    proof = request.POST.get('proof', '')
    password = request.POST.get('password', '')
    if not username or len(username) > 150 or not proof or len(proof) > 256 or not 8 <= len(password) <= 128:
        raise ValidationError('Enter your username, current password or recovery code, and a new password of at least 8 characters.')
    if password != request.POST.get('confirm_password'):
        raise ValidationError('Passwords do not match.')
    User = get_user_model()
    with transaction.atomic():
        matches = list(User.objects.select_for_update().filter(Q(username__iexact=username) | Q(email__iexact=username)).order_by('pk')[:2])
        user = matches[0] if len(matches) == 1 else None
        if not user or not user.is_active:
            User().set_password(proof)
            raise ValidationError('Username or recovery information is incorrect.')
        recovery = AccountRecovery.objects.filter(user=user).first()
        current_ok = user.has_usable_password() and user.check_password(proof)
        if not current_ok and not (recovery and check_password(proof, recovery.code_hash)):
            raise ValidationError('Username or recovery information is incorrect.')
        validate_password(password, user)
        user.set_password(password)
        user.save(update_fields=['password'])
        code = new_recovery_code(user)
    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
    request.session['wearly_recovery_once'] = code
    request.session['wearly_character_setup'] = True
    return redirect('character_setup')


@require_http_methods(['GET', 'POST'])
def character_setup(request):
    if not request.user.is_authenticated:
        return redirect('login')
    from apps.clothing.character import CHOICES, SKINS, HAIR, EYES, character_context
    key = f'user:{request.user.pk}'
    error = ''
    if request.method == 'POST':
        if request.POST.get('action') != 'skip':
            values = {field: request.POST.get(field) for field in CHOICES}
            if any(value not in CHOICES[field] for field, value in values.items()):
                error = 'Choose valid character options.'
            else:
                PersonalProfile.objects.update_or_create(owner_key=key, defaults=values)
        if not error:
            request.session.pop('wearly_character_setup', None)
            request.session.pop('wearly_recovery_once', None)
            return redirect('home')
    response = render(request, 'accounts/character_setup.html', {**character_context(key), 'choices': CHOICES, 'skins': SKINS, 'hair_colors': HAIR, 'eye_colors': EYES, 'recovery_code': request.session.get('wearly_recovery_once', ''), 'error': error}, status=400 if error else 200)
    response['Cache-Control'] = 'private, no-store'
    return response


@require_http_methods(['GET', 'POST'])
@ensure_csrf_cookie
def authentication_view(request, screen='welcome'):
    if signed_in(request) and screen != 'reset':
        return redirect('character_setup' if request.session.get('wearly_character_setup') else 'home')
    error = ''
    username = ''
    sent = False
    status = 200
    if request.method == 'POST':
        if not settings.DEBUG:
            # Best-effort process-local throttle; passwords must remain strong.
            address = request.META.get('REMOTE_ADDR', '')
            key = 'account-attempt:' + sha256(f'{address}:{screen}'.encode()).hexdigest()
            cache.add(key, 0, timeout=300)
            try:
                attempts = cache.incr(key)
            except ValueError:
                cache.set(key, 1, timeout=300)
                attempts = 1
            if attempts > 15:
                return render(request, 'accounts/authentication.html', {**artwork(), 'screen': screen, 'form_error': 'Too many requests. Try again in a few minutes.', 'providers': settings.SOCIALACCOUNT_PROVIDERS if settings.WEARLY_GOOGLE_ENABLED else {}}, status=429)
        if screen == 'login':
            username = request.POST.get('username', '').strip()
            password = request.POST.get('password', '')
            user = None
            if username and len(username) <= 150 and len(password) <= 256:
                User = get_user_model()
                matches = list(User.objects.filter(Q(username__iexact=username) | Q(email__iexact=username)).order_by('pk')[:2])
                if len(matches) == 1:
                    user = authenticate(request, username=matches[0].get_username(), password=password)
                else:
                    # Run the password hasher even for unknown or ambiguous identities.
                    User().set_password(password)
            if user is not None:
                login(request, user)
                remember_style(request)
                return redirect('home')
            error = 'Incorrect username or password.'
            status = 400
        elif screen == 'register':
            try:
                register_account(request)
                return redirect('character_setup')
            except ValidationError as exc:
                error = ' '.join(exc.messages)
                status = 400
        elif screen == 'reset':
            try:
                return reset_account(request)
            except ValidationError as exc:
                error = ' '.join(exc.messages)
                status = 400
        else:
            return redirect('login')
    response = render(request, 'accounts/authentication.html', {
        **artwork(), 'screen': screen, 'form_error': error, 'username': username, 'reset_sent': sent,
        'providers': settings.SOCIALACCOUNT_PROVIDERS if settings.WEARLY_GOOGLE_ENABLED else {}, 'guest_active': guest_signed_in(request),
        'register_name': request.POST.get('full_name', '') if screen == 'register' else '',
        'register_username': request.POST.get('username', '') if screen == 'register' else '',
        'reset_username': request.POST.get('username', request.user.get_username() if request.user.is_authenticated else '') if screen == 'reset' else '',
    }, status=status)
    response['Cache-Control'] = 'no-store'
    return response


@require_POST
def logout_view(request):
    if guest_signed_in(request):
        return redirect('profile')
    logout(request)
    return redirect('login')
