"""Local development settings."""

from .base import *  # noqa: F401,F403

DEBUG = True

# Allow all hosts in local dev
ALLOWED_HOSTS = ["*"]

# Browser auto-reload on file changes (CSS, templates, Python)
INSTALLED_APPS += ["django_browser_reload"]  # noqa: F405
MIDDLEWARE += ["django_browser_reload.middleware.BrowserReloadMiddleware"]  # noqa: F405

# Fallback secret key for local dev only
SECRET_KEY = env(  # noqa: F405
    "SECRET_KEY",
    default="django-insecure-local-dev-only-change-in-production",
)

# SQLite fallback for quick local dev without Docker
if env("DATABASE_URL", default="") == "":  # noqa: F405
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",  # noqa: F405
        }
    }

# Local mode middleware (auto-login for single-user dev)
MIDDLEWARE += ["apps.characters.middleware.LocalModeMiddleware"]  # noqa: F405
LOCAL_MODE = env.bool("LOCAL_MODE", default=True)  # noqa: F405

# Show SQL queries in console
LOGGING["loggers"]["django.db.backends"] = {  # noqa: F405
    "handlers": ["console"],
    "level": "WARNING",
    "propagate": False,
}
