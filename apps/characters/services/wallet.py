"""Wallet balance + journal (with full pagination)."""
import requests

from .esi import ESI_BASE, ESI_DATASOURCE, esi_get


def get_character_wallet_balance(character_id, token):
    """Fetch wallet balance."""
    return esi_get(f"/characters/{character_id}/wallet/", token)


def get_character_wallet_journal(character_id, token, page=1):
    """Fetch wallet journal entries (single page)."""
    return esi_get(f"/characters/{character_id}/wallet/journal/", token, {"page": page})


def get_character_wallet_journal_all(character_id, token):
    """Fetch all wallet journal pages."""
    all_entries = []
    page = 1
    while True:
        headers = {"Authorization": f"Bearer {token}"}
        params = {**ESI_DATASOURCE, "page": page}
        resp = requests.get(
            f"{ESI_BASE}/characters/{character_id}/wallet/journal/",
            headers=headers, params=params, timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        if not data:
            break
        all_entries.extend(data)
        total_pages = int(resp.headers.get("X-Pages", 1))
        if page >= total_pages:
            break
        page += 1
    return all_entries
