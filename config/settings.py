"""
Django settings for Vishal Professional Portfolio project.
"""

import logging
import os
from pathlib import Path
from urllib.parse import unquote, urlparse
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

_settings_logger = logging.getLogger('config.settings')

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env file in project root
load_dotenv(BASE_DIR / '.env')


def _env(key, default=''):
    """Return stripped non-empty environment variable or default."""
    value = os.getenv(key)
    if value is not None and value.strip():
        return value.strip()
    return default


# Security settings
DEBUG = os.getenv('DEBUG', 'False').strip().lower() in ('true', '1', 'yes')

SECRET_KEY = os.getenv('SECRET_KEY')
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = 'django-insecure-dev-only-change-this-in-env-file'
    else:
        raise ImproperlyConfigured('The SECRET_KEY environment variable must be set when DEBUG is False.')

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv('ALLOWED_HOSTS', '127.0.0.1,localhost').split(',')
    if host.strip()
]

RENDER_EXTERNAL_HOSTNAME = _env('RENDER_EXTERNAL_HOSTNAME')
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',')
    if origin.strip()
]
if RENDER_EXTERNAL_HOSTNAME:
    render_origin = f'https://{RENDER_EXTERNAL_HOSTNAME}'
    if render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(render_origin)
for host in ALLOWED_HOSTS:
    if host and host not in ('127.0.0.1', 'localhost', '*') and not host.startswith('.'):
        origin = f'https://{host}'
        if origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)


# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Local apps
    'portfolio.apps.PortfolioConfig',
    'dashboard.apps.DashboardConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'dashboard.context_processors.dashboard_notifications',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'


# Database (MySQL via environment variables)
_db_options = {
    'charset': 'utf8mb4',
    'connect_timeout': 10,
    'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
}
_db_ssl_ca = _env('DB_SSL_CA')
if _db_ssl_ca:
    _db_options['ssl'] = {'ca': _db_ssl_ca}

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': _env('DB_NAME') or _env('MYSQL_ADDON_DB', 'vishal_portfolio_db'),
        'USER': _env('DB_USER') or _env('MYSQL_ADDON_USER', 'root'),
        'PASSWORD': os.getenv('DB_PASSWORD') if os.getenv('DB_PASSWORD') is not None else os.getenv('MYSQL_ADDON_PASSWORD', ''),
        'HOST': _env('DB_HOST') or _env('MYSQL_ADDON_HOST', '127.0.0.1'),
        'PORT': _env('DB_PORT') or _env('MYSQL_ADDON_PORT', '3306'),
        'CONN_MAX_AGE': int(_env('DB_CONN_MAX_AGE', '60')),
        'CONN_HEALTH_CHECKS': True,
        'OPTIONS': _db_options,
    }
}


# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization & Timezone
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATIC_ROOT.mkdir(parents=True, exist_ok=True)

# Media files & Persistent Cloud Storage (User-uploaded content)
MEDIA_ROOT = BASE_DIR / 'media'
MEDIA_URL = '/media/'

_media_backend_pref = _env('MEDIA_STORAGE_BACKEND').lower()

CLOUDINARY_URL = _env('CLOUDINARY_URL')
CLOUDINARY_CLOUD_NAME = _env('CLOUDINARY_CLOUD_NAME')
CLOUDINARY_API_KEY = _env('CLOUDINARY_API_KEY')
CLOUDINARY_API_SECRET = _env('CLOUDINARY_API_SECRET')
CLOUDINARY_MEDIA_PREFIX = _env('CLOUDINARY_MEDIA_PREFIX', 'media').strip('/')

_has_cloudinary = bool(
    CLOUDINARY_URL
    or (CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET)
)

AWS_ACCESS_KEY_ID = _env('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = _env('AWS_SECRET_ACCESS_KEY')
AWS_STORAGE_BUCKET_NAME = _env('AWS_STORAGE_BUCKET_NAME')
AWS_S3_REGION_NAME = _env('AWS_S3_REGION_NAME')
AWS_S3_ENDPOINT_URL = _env('AWS_S3_ENDPOINT_URL')
AWS_S3_CUSTOM_DOMAIN = _env('AWS_S3_CUSTOM_DOMAIN')
AWS_LOCATION = _env('AWS_LOCATION', 'media').strip('/')
AWS_QUERYSTRING_AUTH = os.getenv('AWS_QUERYSTRING_AUTH', 'False').strip().lower() in ('true', '1', 'yes')
AWS_DEFAULT_ACL = _env('AWS_DEFAULT_ACL') or None

_has_s3 = bool(AWS_STORAGE_BUCKET_NAME and AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY)

if _media_backend_pref == 'local':
    _use_cloudinary = False
    _use_s3 = False
elif _media_backend_pref == 'cloudinary':
    if not _has_cloudinary:
        raise ImproperlyConfigured(
            'MEDIA_STORAGE_BACKEND is set to "cloudinary" but Cloudinary credentials are missing.'
        )
    _use_cloudinary = True
    _use_s3 = False
elif _media_backend_pref == 's3':
    if not _has_s3:
        raise ImproperlyConfigured(
            'MEDIA_STORAGE_BACKEND is set to "s3" but AWS/S3 credentials are missing.'
        )
    _use_cloudinary = False
    _use_s3 = True
else:
    _use_cloudinary = _has_cloudinary
    _use_s3 = (not _has_cloudinary) and _has_s3

if _use_cloudinary:
    import cloudinary

    _parsed_cloud_name = ''
    _parsed_api_key = ''
    _parsed_api_secret = ''
    if CLOUDINARY_URL:
        _parsed = urlparse(CLOUDINARY_URL)
        _parsed_cloud_name = (_parsed.hostname or '').strip()
        _parsed_api_key = unquote(_parsed.username or '').strip()
        _parsed_api_secret = unquote(_parsed.password or '').strip()

    _resolved_cloud_name = CLOUDINARY_CLOUD_NAME or _parsed_cloud_name
    _resolved_api_key = CLOUDINARY_API_KEY or _parsed_api_key
    _resolved_api_secret = CLOUDINARY_API_SECRET or _parsed_api_secret

    if _resolved_cloud_name and _resolved_api_key and _resolved_api_secret:
        cloudinary.config(
            cloud_name=_resolved_cloud_name,
            api_key=_resolved_api_key,
            api_secret=_resolved_api_secret,
            secure=True,
        )
    else:
        cloudinary.config(secure=True)
        _cfg = cloudinary.config()
        _resolved_cloud_name = _resolved_cloud_name or _cfg.cloud_name or ''
        _resolved_api_key = _resolved_api_key or _cfg.api_key or ''
        _resolved_api_secret = _resolved_api_secret or _cfg.api_secret or ''

    CLOUDINARY_STORAGE = {
        'CLOUD_NAME': _resolved_cloud_name,
        'API_KEY': _resolved_api_key,
        'API_SECRET': _resolved_api_secret,
    }
    if _resolved_cloud_name:
        MEDIA_URL = f'https://res.cloudinary.com/{_resolved_cloud_name}/'

    _default_storage = {
        'BACKEND': 'config.storage.CloudinaryMediaStorage',
    }
elif _use_s3:
    _s3_options = {
        'access_key': AWS_ACCESS_KEY_ID,
        'secret_key': AWS_SECRET_ACCESS_KEY,
        'bucket_name': AWS_STORAGE_BUCKET_NAME,
        'file_overwrite': False,
        'querystring_auth': AWS_QUERYSTRING_AUTH,
        'default_acl': AWS_DEFAULT_ACL,
        'signature_version': 's3v4',
    }
    if AWS_LOCATION:
        _s3_options['location'] = AWS_LOCATION
    if AWS_S3_REGION_NAME:
        _s3_options['region_name'] = AWS_S3_REGION_NAME
    if AWS_S3_ENDPOINT_URL:
        _s3_options['endpoint_url'] = AWS_S3_ENDPOINT_URL
    if AWS_S3_CUSTOM_DOMAIN:
        _s3_options['custom_domain'] = AWS_S3_CUSTOM_DOMAIN
        _prefix = f'{AWS_LOCATION}/' if AWS_LOCATION else ''
        MEDIA_URL = f'https://{AWS_S3_CUSTOM_DOMAIN}/{_prefix}'

    _default_storage = {
        'BACKEND': 'storages.backends.s3.S3Storage',
        'OPTIONS': _s3_options,
    }
else:
    _default_storage = {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    }
    if not DEBUG:
        _settings_logger.error(
            'Cloudinary/S3 credentials are not configured while DEBUG=False. '
            'Media uploads are falling back to ephemeral local FileSystemStorage and will be lost on restart/redeploy. '
            'Set CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, and CLOUDINARY_API_SECRET (or CLOUDINARY_URL).'
        )

STORAGES = {
    'default': _default_storage,
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}
WHITENOISE_MANIFEST_STRICT = True


# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Authentication URLs for Custom Admin Dashboard
LOGIN_URL = 'dashboard:login'
LOGIN_REDIRECT_URL = 'dashboard:index'
LOGOUT_REDIRECT_URL = 'dashboard:login'


# Security hardening for non-debug environments
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    USE_X_FORWARDED_HOST = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    CSRF_COOKIE_HTTPONLY = True
    SECURE_SSL_REDIRECT = os.getenv('SECURE_SSL_REDIRECT', 'True').strip().lower() in ('true', '1', 'yes')
    SECURE_HSTS_SECONDS = int(os.getenv('SECURE_HSTS_SECONDS', '31536000'))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django.request': {
            'handlers': ['console'],
            'level': 'ERROR',
            'propagate': False,
        },
    },
}
