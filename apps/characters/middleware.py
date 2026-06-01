from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.models import User


class LocalModeMiddleware:
    """Auto-login as a local user when LOCAL_MODE is enabled.

    For self-hosted single-user setups where authentication is unnecessary.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if getattr(settings, "LOCAL_MODE", False) and not request.user.is_authenticated:
            user, _ = User.objects.get_or_create(username="local_user", defaults={"is_staff": True}, )
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")

        return self.get_response(request)
