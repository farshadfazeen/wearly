"""Application entry and account access."""
import logging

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

from apps.clothing.models import PersonalProfile
from .guest_access import guest_owner, guest_signed_in
from .demo_access import SESSION_KEY, demo_signed_in, local_demo, valid_credentials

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


def artwork():
    return {key: path if finders.find(path) else '' for key, path in ARTWORK.items()}


def signed_in(request):
    return request.user.is_authenticated or demo_signed_in(request)


@require_GET
def splash_view(request):
    return render(request, 'onboarding/splash.html')


@require_GET
def start_view(request):
    if signed_in(request) or guest_signed_in(request):
        return redirect('home')
    return redirect('welcome' if request.COOKIES.get('wearly_onboarded') == '1' else 'onboarding')


@require_GET
def onboarding_view(request):
    return render(request, 'onboarding/intro.html', artwork())


def remember_style(request):
    request.session['wearly_style'] = STYLE_MAP.get(request.POST.get('preferred_style', '').lower(), 'Casual')
    request.session.set_expiry(1209600 if request.POST.get('remember') == '1' else 0)


def register_account(request):
    name = request.POST.get('full_name', '').strip()
    email = request.POST.get('email', '').strip().lower()
    password = request.POST.get('password', '')
    if not name or len(name) > 60 or len(email) > 150 or len(password) > 256:
        raise ValidationError('Enter a valid name, email and password.')
    validate_email(email)
    if password != request.POST.get('confirm_password'):
        raise ValidationError('Passwords do not match.')
    User = get_user_model()
    candidate = User(username=email, email=email, first_name=name)
    validate_password(password, candidate)
    try:
        with transaction.atomic():
            if User.objects.filter(email__iexact=email).exists():
                raise ValidationError('Unable to create an account with this email.')
            candidate.set_password(password)
            candidate.save(force_insert=True)
            EmailAddress.objects.create(user=candidate, email=email, primary=True, verified=False)
            if not guest_owner(request):
                PersonalProfile.objects.create(owner_key=f'user:{candidate.pk}', display_name=name)
    except IntegrityError as exc:
        raise ValidationError('Unable to create an account with this email.') from exc
    login(request, candidate, backend='django.contrib.auth.backends.ModelBackend')
    remember_style(request)


@require_http_methods(['GET', 'POST'])
@ensure_csrf_cookie
def authentication_view(request, screen='welcome'):
    if signed_in(request):
        return redirect('home')
    error = ''
    username = ''
    sent = False
    status = 200
    if request.method == 'POST':
        if not settings.DEBUG:
            # A single-worker deployment uses a bounded local throttle.
            address = request.META.get('REMOTE_ADDR', '')
            key = 'account-attempt:' + sha256(f'{address}:{screen}'.encode()).hexdigest()
            cache.add(key, 0, timeout=300)
            try:
                attempts = cache.incr(key)
            except ValueError:
                cache.set(key, 1, timeout=300)
                attempts = 1
            if attempts > 15:
                return render(request, 'accounts/authentication.html', {**artwork(), 'screen': screen, 'form_error': 'Too many requests. Try again in a few minutes.', 'providers': settings.SOCIALACCOUNT_PROVIDERS}, status=429)
        if screen == 'login':
            username = request.POST.get('username', '').strip()
            password = request.POST.get('password', '')
            if local_demo(request) and valid_credentials(username, password):
                request.session.cycle_key()
                request.session[SESSION_KEY] = True
                remember_style(request)
                return redirect('home')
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
                return redirect('home')
            except ValidationError as exc:
                error = ' '.join(exc.messages)
                status = 400
        elif screen == 'reset':
            form = PasswordResetForm(request.POST)
            if not settings.WEARLY_RESET_EMAIL_READY:
                error = 'Password recovery email is not configured yet. Please try again later.'
                status = 503
            elif form.is_valid():
                try:
                    form.save(request=request, use_https=request.is_secure(),
                              email_template_name='accounts/reset_email.txt',
                              subject_template_name='accounts/reset_subject.txt')
                    sent = True
                except Exception:
                    logger.exception('Password reset email could not be sent')
                    error = 'Unable to send the reset link. Please try again later.'
                    status = 503
            else:
                error = 'Enter a valid email address.'
                status = 400
        else:
            return redirect('login')
    response = render(request, 'accounts/authentication.html', {
        **artwork(), 'screen': screen, 'form_error': error, 'username': username, 'reset_sent': sent,
        'providers': settings.SOCIALACCOUNT_PROVIDERS, 'guest_active': guest_signed_in(request),
        'register_name': request.POST.get('full_name', '') if screen == 'register' else '',
        'register_email': request.POST.get('email', '') if screen == 'register' else '',
        'reset_email': request.POST.get('email', '') if screen == 'reset' else '',
    }, status=status)
    response['Cache-Control'] = 'no-store'
    return response


@require_POST
def logout_view(request):
    if guest_signed_in(request):
        return redirect('profile')
    logout(request)
    return redirect('login')
