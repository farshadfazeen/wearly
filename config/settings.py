import os
import secrets
from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
env = environ.Env()
environ.Env.read_env(BASE_DIR / '.env')
ON_VERCEL = bool(os.environ.get('VERCEL') or os.environ.get('VERCEL_ENV'))
DEBUG = False if ON_VERCEL else env.bool('DJANGO_DEBUG', default=True)
SECRET_KEY = env('DJANGO_SECRET_KEY', default='')
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured('Set DJANGO_SECRET_KEY for production.')
    # Persist the development key so sessions survive server restarts.
    key_file = BASE_DIR / '.local-secret'
    if not key_file.exists():
        try:
            with key_file.open('x', encoding='utf-8') as stream:
                stream.write(secrets.token_urlsafe(64))
        except FileExistsError:
            pass
    SECRET_KEY = key_file.read_text(encoding='utf-8').strip()
ALLOWED_HOSTS = env.list('DJANGO_ALLOWED_HOSTS', default=['localhost', '127.0.0.1', '[::1]'] if DEBUG else [])
if ON_VERCEL:
    ALLOWED_HOSTS = list(dict.fromkeys(ALLOWED_HOSTS + ['wearly-v1.vercel.app', 'wearly-app.vercel.app', 'wearly-bice-mu.vercel.app'] + [os.environ[k] for k in ('VERCEL_URL', 'VERCEL_PROJECT_PRODUCTION_URL') if os.environ.get(k)]))
if not DEBUG and (not ALLOWED_HOSTS or '*' in ALLOWED_HOSTS):
    raise ImproperlyConfigured('Set explicit DJANGO_ALLOWED_HOSTS for production.')
CSRF_TRUSTED_ORIGINS = env.list('DJANGO_CSRF_TRUSTED_ORIGINS', default=[])
if ON_VERCEL:
    CSRF_TRUSTED_ORIGINS = list(dict.fromkeys(CSRF_TRUSTED_ORIGINS + ['https://' + host for host in ALLOWED_HOSTS if not host.startswith('.') and host != '*']))
WEARLY_DEMO_ENABLED = False
INSTALLED_APPS = [
    'django.contrib.admin', 'django.contrib.auth', 'django.contrib.contenttypes',
    'django.contrib.sessions', 'django.contrib.messages', 'django.contrib.staticfiles',
    'apps.clothing.apps.ClothingConfig',
    'allauth', 'allauth.account', 'allauth.socialaccount',
    'allauth.socialaccount.providers.google', 'allauth.socialaccount.providers.github',
    'allauth.socialaccount.providers.apple',
]
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware', 'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware', 'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware', 'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware', 'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',
    'config.demo_access.DemoAccessMiddleware',
]
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [BASE_DIR / 'templates'], 'APP_DIRS': True,
    'OPTIONS': {'context_processors': [
        'django.template.context_processors.request', 'django.contrib.auth.context_processors.auth',
        'django.contrib.messages.context_processors.messages',
    ]},
}]
WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'
if ON_VERCEL and not env('DATABASE_URL', default=''):
    raise ImproperlyConfigured('Set DATABASE_URL to the hosted PostgreSQL connection string.')
DATABASES = {'default': env.db('DATABASE_URL') if env('DATABASE_URL', default='') else {
    'ENGINE': 'django.db.backends.sqlite3', 'NAME': BASE_DIR / 'db.sqlite3',
}}
if not DATABASES['default'].get('ENGINE'):
    raise ImproperlyConfigured('DATABASE_URL must be a valid PostgreSQL connection URL.')
if DATABASES['default']['ENGINE'].endswith('sqlite3'):
    DATABASES['default']['OPTIONS'] = {'timeout': 20}
else:
    DATABASES['default']['CONN_MAX_AGE'] = 0 if ON_VERCEL else 60
    DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'] = True
if ON_VERCEL and DATABASES['default']['ENGINE'] != 'django.db.backends.postgresql':
    raise ImproperlyConfigured('Vercel requires PostgreSQL, not local SQLite.')
AUTH_PASSWORD_VALIDATORS = [{'NAME': 'django.contrib.auth.password_validation.' + validator} for validator in (
    'UserAttributeSimilarityValidator', 'MinimumLengthValidator', 'CommonPasswordValidator', 'NumericPasswordValidator',
)]
LANGUAGE_CODE = 'en-us'
TIME_ZONE = env('DJANGO_TIME_ZONE', default='Asia/Colombo')
USE_I18N = True
USE_TZ = True
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
STORAGES = {'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
            'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'}}
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'home'
LOGOUT_REDIRECT_URL = 'login'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_SSL_REDIRECT = not DEBUG
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
if ON_VERCEL or env.bool('DJANGO_TRUST_PROXY_SSL', default=False):
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
DATA_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
EMAIL_BACKEND = env('DJANGO_EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend' if DEBUG else 'django.core.mail.backends.smtp.EmailBackend')
EMAIL_HOST = env('EMAIL_HOST', default='localhost')
EMAIL_PORT = env.int('EMAIL_PORT', default=587)
EMAIL_HOST_USER = env('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', default='')
EMAIL_USE_TLS = env.bool('EMAIL_USE_TLS', default=True)
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='Wearly <noreply@example.com>')
EMAIL_TIMEOUT = 15

AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]
ACCOUNT_LOGIN_METHODS = {'username', 'email'}
ACCOUNT_SIGNUP_FIELDS = ['username*', 'email', 'password1*', 'password2*']
ACCOUNT_EMAIL_VERIFICATION = 'optional'
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_EMAIL_NOTIFICATIONS = False
SOCIALACCOUNT_EMAIL_VERIFICATION = 'none'
SOCIALACCOUNT_LOGIN_ON_GET = False
SOCIALACCOUNT_EMAIL_AUTHENTICATION = False
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = False
SOCIALACCOUNT_STORE_TOKENS = False
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_PROVIDERS = {}
for provider, extra in [('google', {'SCOPE': ['profile', 'email'], 'OAUTH_PKCE_ENABLED': True}),
                        ('github', {'SCOPE': ['user:email']})]:
    client_id = env(provider.upper() + '_CLIENT_ID', default='')
    client_secret = env(provider.upper() + '_CLIENT_SECRET', default='')
    if client_id and client_secret:
        SOCIALACCOUNT_PROVIDERS[provider] = {**extra, 'APPS': [{'client_id': client_id, 'secret': client_secret, 'key': ''}]}
apple_id = env('APPLE_CLIENT_ID', default='')
apple_team = env('APPLE_TEAM_ID', default='')
apple_key = env('APPLE_KEY_ID', default='')
apple_certificate = env('APPLE_PRIVATE_KEY', default='').replace('\\n', '\n')
if all((apple_id, apple_team, apple_key, apple_certificate)):
    SOCIALACCOUNT_PROVIDERS['apple'] = {'APPS': [{'client_id': apple_id, 'secret': apple_key,
        'key': apple_team, 'settings': {'certificate_key': apple_certificate}}]}
PASSWORD_RESET_TIMEOUT = 3600
WEARLY_RESET_EMAIL_READY = (DEBUG or bool(EMAIL_HOST_USER and EMAIL_HOST_PASSWORD and EMAIL_HOST != 'localhost'))
ACCOUNT_ADAPTER = 'config.social_adapter.WearlyAccountAdapter'
WEARLY_GOOGLE_ENABLED = env.bool('WEARLY_GOOGLE_ENABLED', default=False)
SOCIALACCOUNT_ADAPTER = 'config.social_adapter.WearlySocialAdapter'

WHITENOISE_MAX_AGE = 86400 if not DEBUG else 0
