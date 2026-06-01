"""EVE SSO authentication flow: login, add character, callback, logout."""
import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.shortcuts import redirect

from .. import services
from ..models import EveCharacter

logger = logging.getLogger(__name__)


def sso_login(request):
    """Initiate EVE SSO login flow."""
    if not settings.ESI_CLIENT_ID:
        messages.error(request, "ESI is not configured. Set ESI_CLIENT_ID and ESI_SECRET_KEY in .env")
        return redirect("/")

    state = services.generate_state()
    request.session["sso_state"] = state
    request.session["sso_action"] = "login"
    return redirect(services.get_authorize_url(state))


def sso_add_character(request):
    """Initiate EVE SSO flow to add another character."""
    if not settings.ESI_CLIENT_ID:
        messages.error(request, "ESI is not configured.")
        return redirect("/")

    state = services.generate_state()
    request.session["sso_state"] = state
    request.session["sso_action"] = "add_character"
    return redirect(services.get_authorize_url(state))


def sso_callback(request):
    """Handle EVE SSO OAuth2 callback."""
    code = request.GET.get("code")
    state = request.GET.get("state")
    session_state = request.session.pop("sso_state", None)
    action = request.session.pop("sso_action", "login")

    if not code or not state or state != session_state:
        messages.error(request, "Invalid SSO callback. Please try again.")
        return redirect("/")

    try:
        token_data = services.exchange_code(code)
        char_info = services.decode_token(token_data["access_token"])
    except Exception:
        logger.exception("SSO token exchange failed")
        messages.error(request, "SSO authentication failed. Please try again.")
        return redirect("/")

    character_id = char_info["character_id"]
    character_name = char_info["character_name"]
    owner_hash = char_info["owner_hash"]
    scopes = " ".join(char_info["scopes"]) if isinstance(char_info["scopes"], list) else char_info["scopes"]

    # Fetch corp/alliance info from ESI
    try:
        public_info = services.get_character_public_info(character_id)
    except Exception:
        logger.exception("Failed to fetch character public info")
        public_info = {"corporation_id": None, "corporation_name": "", "alliance_id": None, "alliance_name": "", }

    existing = EveCharacter.objects.filter(character_id=character_id).first()

    if existing:
        # Character already known — update tokens and log in as its owner
        existing.access_token = token_data["access_token"]
        existing.refresh_token = token_data.get("refresh_token", "")
        existing.token_expiry = char_info["expiry"]
        existing.scopes = scopes
        existing.owner_hash = owner_hash
        existing.character_name = character_name
        existing.corporation_id = public_info["corporation_id"]
        existing.corporation_name = public_info["corporation_name"]
        existing.alliance_id = public_info["alliance_id"]
        existing.alliance_name = public_info["alliance_name"]
        existing.save()

        if action == "add_character" and request.user.is_authenticated:
            if existing.owner != request.user:
                # Transfer character to current user's account
                existing.owner = request.user
                existing.save(update_fields=["owner"])
                messages.success(request, f"{character_name} has been added to your account.")
            else:
                messages.info(request, f"{character_name} is already on your account.")
        else:
            login(request, existing.owner, backend="django.contrib.auth.backends.ModelBackend")
            request.session["active_character_id"] = character_id
            messages.success(request, f"Logged in as {character_name}")

    else:
        # New character
        if action == "add_character" and request.user.is_authenticated:
            owner = request.user
        else:
            # Create a new Django user for this character
            username = f"eve_{character_id}"
            owner = User.objects.create_user(username=username)

        character = EveCharacter.objects.create(character_id=character_id,
                character_name=character_name,
                owner=owner,
                access_token=token_data["access_token"],
                refresh_token=token_data.get("refresh_token", ""),
                token_expiry=char_info["expiry"],
                scopes=scopes,
                owner_hash=owner_hash,
                corporation_id=public_info["corporation_id"],
                corporation_name=public_info["corporation_name"],
                alliance_id=public_info["alliance_id"],
                alliance_name=public_info["alliance_name"], )

        if not request.user.is_authenticated or action == "login":
            login(request, owner, backend="django.contrib.auth.backends.ModelBackend")

        request.session["active_character_id"] = character_id
        messages.success(request, f"{character_name} has been added.")

    return redirect("/")


def sso_logout(request):
    """Log out the current user."""
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("/")
