"""
Django settings for haleun project.
"""

from datetime import timedelta
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent.parent


def _load_env_file(env_path: Path) -> None:
    """Load key=value pairs from .env using python-dotenv or a minimal stdlib fallback."""
    if not env_path.is_file():
        return
    try:
        from dotenv import load_dotenv

        load_dotenv(env_path)
        return
    except ImportError:
        pass

    for raw_line in env_path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


_load_env_file(BASE_DIR / '.env')
_load_env_file(REPO_ROOT / '.env')


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {'1', 'true', 'yes', 'on'}


def _env_list(name: str, default: list[str]) -> list[str]:
    raw = os.environ.get(name, '').strip()
    if not raw:
        return default
    return [item.strip() for item in raw.split(',') if item.strip()]


SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-haleun-dev-only-change-before-production',
)
DEBUG = _env_bool('DJANGO_DEBUG', default=True)
ALLOWED_HOSTS = _env_list('DJANGO_ALLOWED_HOSTS', ["localhost",
    "127.0.0.1",
    "backend",
    "melon-workstation.tailed390f.ts.net",])
if "melon-gpu.tailed390f.ts.net" not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append("melon-gpu.tailed390f.ts.net")


INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'corsheaders',
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'learning',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'haleun.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'haleun.wsgi.application'
ASGI_APPLICATION = 'haleun.asgi.application'


AUTH_USER_MODEL = 'learning.User'


DB_ENGINE = os.environ.get('DB_ENGINE', 'postgres').strip().lower()
if DB_ENGINE == 'sqlite':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ.get('POSTGRES_DB', 'haleun'),
            'USER': os.environ.get('POSTGRES_USER', 'haleun_user'),
            'PASSWORD': os.environ.get('POSTGRES_PASSWORD', 'haleun_pass'),
            'HOST': os.environ.get('POSTGRES_HOST', 'db'),
            'PORT': os.environ.get('POSTGRES_PORT', '5432'),
        }
    }


AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

CORS_ALLOWED_ORIGINS = _env_list(
    'CORS_ALLOWED_ORIGINS',
    [
        'http://localhost:5173',
        'http://127.0.0.1:5173',
        'http://localhost:5174',
        'https://melon-workstation.tailed390f.ts.net',
        'https://melon-gpu.tailed390f.ts.net',
    ],
)
CORS_ALLOW_CREDENTIALS = True

CSRF_TRUSTED_ORIGINS = _env_list(
    'CSRF_TRUSTED_ORIGINS',
    [
        'http://localhost:5173',
        'http://127.0.0.1:5173',
        'http://localhost:5174',
        'https://melon-workstation.tailed390f.ts.net',
        'https://melon-gpu.tailed390f.ts.net',
    ],
)


# AI Provider & Token Quota (ADR-04 Hybrid + ADR-06 Google Gemini)
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', '')
GEMINI_DEFAULT_MODEL = os.environ.get('GEMINI_DEFAULT_MODEL', 'gemini-3.5-flash-lite')
GEMINI_LLM_MODEL = os.environ.get('GEMINI_LLM_MODEL', GEMINI_DEFAULT_MODEL)
GEMINI_STT_MODEL = os.environ.get('GEMINI_STT_MODEL', 'gemini-3.5-transcribe')
GEMINI_TTS_MODEL = os.environ.get('GEMINI_TTS_MODEL', 'gemini-3.8-flash-tts')
GEMINI_TTS_VOICE = os.environ.get('GEMINI_TTS_VOICE', 'Kore')
LLM_PROVIDER = os.environ.get(
    'LLM_PROVIDER', 'gemini' if GEMINI_API_KEY else 'external'
)
DEFAULT_LLM_PROVIDER = os.environ.get('DEFAULT_LLM_PROVIDER', LLM_PROVIDER)
DEFAULT_LLM_MODEL = os.environ.get(
    'DEFAULT_LLM_MODEL',
    os.environ.get('LLM_MODEL', 'nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free'),
)
SPEECH_PROVIDER = os.environ.get(
    'SPEECH_PROVIDER', 'external'
)
DEFAULT_INITIAL_TOKENS = int(os.environ.get('DEFAULT_INITIAL_TOKENS', '50000'))
API_KEY_ENCRYPTION_KEY = os.environ.get('API_KEY_ENCRYPTION_KEY', '')
LESSON_PASSING_SCORE = float(os.environ.get('LESSON_PASSING_SCORE', '70'))
DIAGNOSTIC_LEVEL_THRESHOLDS = [
    (0, 'A1'),
    (50, 'A2'),
    (70, 'B1'),
    (85, 'B2'),
]


LANGUAGE_CODE = 'es-co'
TIME_ZONE = 'America/Bogota'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Speech Service configuration

SPEECH_SERVICE_URL = os.getenv("SPEECH_SERVICE_URL", "")
SPEECH_API_KEY = os.getenv("SPEECH_API_KEY", "")
SPEECH_SERVICE_TIMEOUT = int(os.getenv("SPEECH_SERVICE_TIMEOUT", "120"))

# LLM Service configuration

LLM_BASE_URL = os.getenv("LLM_BASE_URL", "")
LLM_MODEL = os.getenv("LLM_MODEL", "")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "120"))
