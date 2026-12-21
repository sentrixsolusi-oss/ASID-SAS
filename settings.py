import os
import dj_database_url
SECRET_KEY=os.environ['SECRET_KEY']
INTERNAL_ALERT_TOKEN=os.getenv('INTERNAL_ALERT_TOKEN','')
DEBUG=False
ALLOWED_HOSTS=['localhost','127.0.0.1']+[x for x in [os.getenv('RAILWAY_PUBLIC_DOMAIN'),os.getenv('PUBLIC_DOMAIN')] if x]
CSRF_TRUSTED_ORIGINS=['https://'+x for x in ALLOWED_HOSTS if x not in ['localhost','127.0.0.1']]
ROOT_URLCONF='urls'
INSTALLED_APPS=['django.contrib.admin','django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','alerts']
MIDDLEWARE=['django.middleware.security.SecurityMiddleware','whitenoise.middleware.WhiteNoiseMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
DATABASES={'default':dj_database_url.config(default='sqlite:///db.sqlite3',conn_max_age=60)}
TEMPLATES=[{'BACKEND':'django.template.backends.django.DjangoTemplates','DIRS':[],'APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages']}}]
STATIC_URL='/static/'
STATIC_ROOT='staticfiles'
TIME_ZONE='Asia/Jakarta'
USE_TZ=True
DEFAULT_AUTO_FIELD='django.db.models.BigAutoField'
SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO','https')
SESSION_COOKIE_SECURE=bool(os.getenv('RAILWAY_PUBLIC_DOMAIN'))
CSRF_COOKIE_SECURE=SESSION_COOKIE_SECURE
# SAS Session Configuration
SESSION_COOKIE_AGE = 60 * 60 * 24 * 30
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'

# GitHub Codespaces Configuration
# GitHub Codespaces Configuration
if os.getenv('CODESPACE_NAME'):

    CODESPACE_DOMAIN = (
        f"{os.getenv('CODESPACE_NAME')}-8000."
        f"{os.getenv('GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN', 'app.github.dev')}"
    )

    ALLOWED_HOSTS += [
        CODESPACE_DOMAIN,
        'localhost',
        '127.0.0.1',
    ]

    CSRF_TRUSTED_ORIGINS += [
        f'https://{CODESPACE_DOMAIN}',
        'http://localhost:8000',
        'http://127.0.0.1:8000',
    ]

    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True


# ==========================================
# SAS V2.0 - REAL-TIME CONFIGURATION
# ==========================================

INSTALLED_APPS = [
    'daphne',
    'channels',
] + INSTALLED_APPS

ASGI_APPLICATION = 'settings_asgi.application'

REDIS_URL = os.getenv('REDIS_URL')

if REDIS_URL:
    CHANNEL_LAYERS = {
        'default': {
            'BACKEND': 'channels_redis.core.RedisChannelLayer',
            'CONFIG': {
                'hosts': [REDIS_URL],
            },
        },
    }

elif os.getenv('RAILWAY_PUBLIC_DOMAIN'):
    raise RuntimeError('REDIS_URL must be configured on Railway.')

else:
    CHANNEL_LAYERS = {
        'default': {
            'BACKEND': 'channels.layers.InMemoryChannelLayer',
        },
    }

# ==========================================
# SAS Desktop Agent Configuration
# ==========================================

SAS_DEVICE_TOKEN = os.getenv(
    'SAS_DEVICE_TOKEN',
    ''
)
