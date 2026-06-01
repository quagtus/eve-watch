"""Production settings."""

from .base import *  # noqa: F401,F403

DEBUG = False

# Must be set via environment
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")  # noqa: F405

# ── Security ─────────────────────────────────────────────────
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)  # noqa: F405
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
# HSTS: start low (e.g. 300s) on first deploy, raise to 31536000 only after
# verifying HTTPS works end-to-end. Setting it high too early can lock browsers
# out of the domain for up to a year if the cert misbehaves.
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=300)  # noqa: F405
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", default=False)  # noqa: F405
SECURE_HSTS_PRELOAD = env.bool("SECURE_HSTS_PRELOAD", default=False)  # noqa: F405
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# ── Logging ──────────────────────────────────────────────────
LOGGING["root"]["level"] = "WARNING"  # noqa: F405
LOGGING["loggers"]["apps"]["level"] = "INFO"  # noqa: F405

# ── Performance ────────────────────────────────────────────���─
CONN_MAX_AGE = env.int("CONN_MAX_AGE", default=60)  # noqa: F405
DATABASES["default"]["CONN_MAX_AGE"] = CONN_MAX_AGE  # noqa: F405
