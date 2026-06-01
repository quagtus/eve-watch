import logging

import requests

from .esi import ESI_BASE, ESI_DATASOURCE

logger = logging.getLogger(__name__)


def get_character_assets(character_id, token):
    """Fetch all character assets (handles pagination)."""
    all_assets = []
    page = 1
    while True:
        headers = {"Authorization": f"Bearer {token}"}
        params = {**ESI_DATASOURCE, "page": page}
        resp = requests.get(f"{ESI_BASE}/characters/{character_id}/assets/", headers=headers, params=params,
            timeout=30, )
        resp.raise_for_status()
        data = resp.json()
        all_assets.extend(data)
        total_pages = int(resp.headers.get("X-Pages", 1))
        if page >= total_pages:
            break
        page += 1
    return all_assets


def get_asset_names(character_id, token, item_ids):
    """Resolve custom names for asset items (e.g. named ships/containers)."""
    if not item_ids:
        return {}
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json", }
    names = {}
    for i in range(0, len(item_ids), 1000):
        batch = item_ids[i:i + 1000]
        try:
            resp = requests.post(f"{ESI_BASE}/characters/{character_id}/assets/names/", headers=headers,
                params=ESI_DATASOURCE, json=batch, timeout=15, )
            resp.raise_for_status()
            for entry in resp.json():
                if entry.get("name") and entry["name"] != "None":
                    names[entry["item_id"]] = entry["name"]
        except requests.RequestException:
            logger.warning("Asset names batch failed for character %s", character_id)
    return names
