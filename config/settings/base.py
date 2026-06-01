"""Base settings shared across all environments."""

import environ
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
environ.Env.read_env(os.path.join(BASE_DIR, ".env"))

# ── Core ─────────────────────────────────────────────────────
SECRET_KEY = env("SECRET_KEY")
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "django_htmx",
    "django_celery_beat",
    "roman",
    # Local apps
    "apps.core",
    "apps.universe",
    "apps.characters",
    "apps.planetary",
    "apps.notifications",
    "apps.planner",
    "apps.mail",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django_htmx.middleware.HtmxMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.characters.context_processors.active_character",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# ── Database ─────────────────────────────────────────────────
DATABASES = {
    "default": env.db("DATABASE_URL", default="postgres://postgres:postgres@localhost:5432/eve_dashboard"),
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ── Cache ────────────────────────────────────────────────────
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": env("REDIS_URL", default="redis://localhost:6379/0"),
    },
}

# ── Auth ─────────────────────────────────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL = "/sso/login/"

# ── i18n / Timezone ──────────────────────────────────────────
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = False
USE_TZ = True

# ── Static files ─────────────────────────────────────────────
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# ── Celery ───────────────────────────────────────────────────
CELERY_BROKER_URL = env("CELERY_BROKER_URL", default="redis://localhost:6379/1")
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", default="redis://localhost:6379/2")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = "UTC"
_HOURLY = 3600
_FIVE_MIN = 300
CELERY_BEAT_SCHEDULE = {
    name: {"task": task, "schedule": schedule}
    for name, task, schedule in [
        ("refresh-all-characters", "characters.refresh_all_characters", _HOURLY),
        ("refresh-all-colonies", "planetary.refresh_all_colonies", _HOURLY),
        ("check-extractor-events", "notifications.check_extractor_events", _HOURLY),
        ("check-contract-events", "notifications.check_contract_events", _HOURLY),
        ("check-skill-events", "notifications.check_skill_events", _HOURLY),
        ("check-implant-events", "notifications.check_implant_events", _HOURLY),
        ("check-booster-events", "notifications.check_booster_events", _FIVE_MIN),
    ]
}

# ── EVE Ref ──────────────────────────────────────────────────
EVE_REF_BASE_URL = env("EVE_REF_BASE_URL", default="https://ref-data.everef.net")
EVE_REF_IMPORT_WORKERS = env.int("EVE_REF_IMPORT_WORKERS", default=20)

# ── ESI ──────────────────────────────────────────────────────
ESI_CLIENT_ID = env("ESI_CLIENT_ID", default="")
ESI_SECRET_KEY = env("ESI_SECRET_KEY", default="")
ESI_CALLBACK_URL = env("ESI_CALLBACK_URL", default="http://localhost:8000/sso/callback/")

# ── EVE Image Server ────────────────────────────────────────
EVE_IMAGE_SERVER = "https://images.evetech.net"

# ── Janice (market pricing) ──────────────────────────────────
JANICE_API_BASE_URL = env("JANICE_API_BASE_URL", default="https://janice.e-351.com/api/rest/v2")
JANICE_API_KEY = env("JANICE_API_KEY", default="")
JANICE_MARKET_ID = env.int("JANICE_MARKET_ID", default=2)  # 2 = Jita
JANICE_CACHE_TTL = env.int("JANICE_CACHE_TTL", default=3600)  # 1 hour
JANICE_BATCH_SIZE = env.int("JANICE_BATCH_SIZE", default=200)

# ── Logging ──────────────────────────────────────────────────
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {name} {message}",
            "style": "{",
        },
        "simple": {
            "format": "{levelname} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "apps": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "celery": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}
