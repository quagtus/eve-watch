"""EVE SSO OAuth2 flow + token refresh."""
import base64
import json
import logging
import secrets
from datetime import timedelta
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)

AUTH_URL = "https://login.eveonline.com/v2/oauth/authorize"
TOKEN_URL = "https://login.eveonline.com/v2/oauth/token"

DEFAULT_SCOPES = ["esi-skills.read_skills.v1", "esi-skills.read_skillqueue.v1", "esi-assets.read_assets.v1",
    "esi-wallet.read_character_wallet.v1", "esi-markets.read_character_orders.v1",
    "esi-industry.read_character_jobs.v1", "esi-contracts.read_character_contracts.v1", "esi-mail.read_mail.v1",
    "esi-mail.send_mail.v1", "esi-calendar.read_calendar_events.v1", "esi-planets.manage_planets.v1",
    "esi-location.read_location.v1", "esi-location.read_online.v1", "esi-killmails.read_killmails.v1",
    "esi-characters.read_standings.v1", "esi-characters.read_notifications.v1", "esi-clones.read_clones.v1",
    "esi-clones.read_implants.v1", "esi-characters.read_blueprints.v1", "esi-fittings.read_fittings.v1",
    "esi-fittings.write_fittings.v1", "esi-search.search_structures.v1", "esi-universe.read_structures.v1", ]


def generate_state():
    return secrets.token_urlsafe(32)


def get_authorize_url(state, scopes=None):
    if scopes is None:
        scopes = DEFAULT_SCOPES
    params = {"response_type": "code", "redirect_uri": settings.ESI_CALLBACK_URL, "client_id": settings.ESI_CLIENT_ID,
        "scope": " ".join(scopes), "state": state, }
    return f"{AUTH_URL}?{urlencode(params)}"


def exchange_code(code):
    """Exchange authorization code for tokens."""
    resp = requests.post(TOKEN_URL, data={"grant_type": "authorization_code", "code": code},
        auth=(settings.ESI_CLIENT_ID, settings.ESI_SECRET_KEY),
        headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=15, )
    resp.raise_for_status()
    return resp.json()


def refresh_access_token(refresh_token):
    """Refresh an expired access token."""
    resp = requests.post(TOKEN_URL, data={"grant_type": "refresh_token", "refresh_token": refresh_token},
        auth=(settings.ESI_CLIENT_ID, settings.ESI_SECRET_KEY),
        headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=15, )
    resp.raise_for_status()
    return resp.json()


def decode_token(access_token):
    """Decode JWT payload without verification (EVE SSO v2).

    Returns dict with character_id, character_name, owner_hash, scopes, expiry.
    """
    parts = access_token.split(".")
    if len(parts) != 3:
        raise ValueError("Invalid JWT format")

    payload = parts[1]
    padding = 4 - len(payload) % 4
    if padding != 4:
        payload += "=" * padding

    decoded = json.loads(base64.urlsafe_b64decode(payload))

    sub = decoded.get("sub", "")
    character_id = int(sub.split(":")[-1])

    return {"character_id": character_id, "character_name": decoded.get("name", ""),
        "owner_hash": decoded.get("owner", ""), "scopes": decoded.get("scp", []),
        "expiry": timezone.now() + timedelta(seconds=decoded.get("exp", 1200) - decoded.get("iat", 0)), }


def get_valid_token(character):
    """Get a valid access token for a character, refreshing if needed.

    Returns the access token string, or None if unavailable.
    """
    now = timezone.now()
    if character.token_expiry and character.token_expiry > now + timedelta(seconds=60):
        return character.access_token

    if not character.refresh_token:
        return None

    try:
        token_data = refresh_access_token(character.refresh_token)
        char_info = decode_token(token_data["access_token"])
        character.access_token = token_data["access_token"]
        character.refresh_token = token_data.get("refresh_token", character.refresh_token)
        character.token_expiry = char_info["expiry"]
        character.save(update_fields=["access_token", "refresh_token", "token_expiry"])
        return character.access_token
    except Exception:
        logger.exception("Token refresh failed for %s", character.character_name)
        return None
