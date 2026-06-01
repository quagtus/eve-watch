"""ESI mail services — read, send, delete, and character search."""

import logging

import requests

from apps.characters.services import ESI_BASE, ESI_DATASOURCE, esi_get, resolve_universe_names

logger = logging.getLogger(__name__)


def get_mail_headers(character_id, token, last_mail_id=None):
    """Fetch up to 50 mail headers, optionally before a given mail_id."""
    params = {}
    if last_mail_id:
        params["last_mail_id"] = last_mail_id
    return esi_get(f"/characters/{character_id}/mail/", token, params)


def get_mail_body(character_id, mail_id, token):
    """Fetch a single mail's full details (body, recipients, etc.)."""
    return esi_get(f"/characters/{character_id}/mail/{mail_id}/", token)


def get_mail_labels(character_id, token):
    """Fetch mail labels and unread counts."""
    return esi_get(f"/characters/{character_id}/mail/labels/", token)


def delete_mail(character_id, mail_id, token):
    """Delete a mail from the character's mailbox."""
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.delete(
        f"{ESI_BASE}/characters/{character_id}/mail/{mail_id}/",
        headers=headers,
        params=ESI_DATASOURCE,
        timeout=15,
    )
    resp.raise_for_status()


def send_mail(character_id, token, recipients, subject, body, approved_cost=0):
    """Send a mail via ESI.

    recipients: list of {"recipient_id": int, "recipient_type": str}
    Returns the new mail_id.
    """
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    payload = {
        "recipients": recipients,
        "subject": subject,
        "body": body,
        "approved_cost": approved_cost,
    }
    resp = requests.post(
        f"{ESI_BASE}/characters/{character_id}/mail/",
        headers=headers,
        json=payload,
        params=ESI_DATASOURCE,
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()


def search_characters(character_id, token, query):
    """Search for characters by name using ESI search.

    Returns list of {"id": int, "name": str}.
    Requires esi-search.search_structures.v1 scope.
    """
    if len(query) < 3:
        return []

    # Step 1: Search for character IDs
    try:
        result = esi_get(
            f"/characters/{character_id}/search/",
            token,
            {"categories": "character", "search": query},
        )
    except requests.RequestException:
        logger.exception("ESI character search failed for query=%s", query)
        return []

    char_ids = result.get("character", [])
    if not char_ids:
        return []

    # Limit to first 10 results
    char_ids = char_ids[:10]

    # Step 2: Resolve IDs to names
    return resolve_universe_names(char_ids)
