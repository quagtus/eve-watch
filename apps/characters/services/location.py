"""Character location + station/structure/system name resolution."""
import logging

import requests
from django.core.cache import cache

from .esi import ESI_BASE, ESI_DATASOURCE, esi_get
from .sso import get_valid_token

logger = logging.getLogger(__name__)


def get_character_location(character_id, token):
    """Fetch character location."""
    return esi_get(f"/characters/{character_id}/location/", token)


def resolve_universe_names(ids):
    """POST a batch of IDs to /universe/names/ for resolution.

    Returns a list of {"id": int, "name": str, "category": str} dicts.
    Returns [] on error or empty input.
    """
    if not ids:
        return []
    try:
        resp = requests.post(f"{ESI_BASE}/universe/names/", json=list(ids), params=ESI_DATASOURCE,
            headers={"Content-Type": "application/json"}, timeout=15, )
        resp.raise_for_status()
        return [{"id": r["id"], "name": r["name"], "category": r.get("category", "")} for r in resp.json()]
    except requests.RequestException:
        logger.exception("ESI name resolution failed for %d IDs", len(ids))
        return []


def get_system_info(system_id):
    """Fetch solar system info (cached 24h — system names never change)."""
    cache_key = f"esi_system_{system_id}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached
    data = esi_get(f"/universe/systems/{system_id}/")
    cache.set(cache_key, data, 86400)
    return data


def get_station_info(station_id):
    """Fetch NPC station info (cached 24h — station names never change)."""
    cache_key = f"esi_station_{station_id}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached
    data = esi_get(f"/universe/stations/{station_id}/")
    cache.set(cache_key, data, 86400)
    return data


def get_structure_info(structure_id, token):
    """Fetch player structure info (cached 1h). Requires esi-universe.read_structures.v1.

    Cache is global — once ANY character resolves a structure name, all characters see it.
    """
    cache_key = f"esi_structure_{structure_id}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached
    data = esi_get(f"/universe/structures/{structure_id}/", token)
    cache.set(cache_key, data, 3600)
    return data


def get_dogma_effect(type_id):
    """Fetch type dogma info (to check booster effects)."""
    return esi_get(f"/universe/types/{type_id}/")


def resolve_location_name(location_id, token=None, system_name=""):
    """Resolve a location ID to a name.

    Tries: cached result → NPC station → player structure → /universe/names/.
    For player structures, uses the provided token (character-specific).
    Falls back to "System - Citadel" format when structure lookup fails.
    """
    cache_key = f"esi_locname_{location_id}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    if 60000000 <= location_id <= 64000000:
        try:
            name = get_station_info(location_id).get("name", "")
            if name:
                cache.set(cache_key, name, 86400)
                return name
        except Exception:
            pass

    if location_id > 1000000000000 and token:
        try:
            data = get_structure_info(location_id, token)
            name = data.get("name", "")
            if name:
                cache.set(cache_key, name, 3600)
                return name
        except Exception:
            logger.warning("Structure lookup failed for %s", location_id)

    results = resolve_universe_names([location_id])
    if results:
        name = results[0].get("name", "")
        if name:
            cache.set(cache_key, name, 86400)
            return name

    if location_id > 1000000000000 and system_name:
        return f"{system_name} - Citadel"

    return ""


def resolve_location_names_for_user(location_ids, user):
    """Resolve multiple location IDs by trying each character's token.

    For player structures, different characters may have access to different
    structures. This tries all available character tokens until a name is found.
    """
    results = {}
    unresolved_structures = set()

    for loc_id in location_ids:
        cached = cache.get(f"esi_locname_{loc_id}")
        if cached:
            results[loc_id] = cached
        elif 60000000 <= loc_id <= 64000000:
            try:
                name = get_station_info(loc_id).get("name", "")
                if name:
                    cache.set(f"esi_locname_{loc_id}", name, 86400)
                    results[loc_id] = name
            except Exception:
                unresolved_structures.add(loc_id)
        elif loc_id > 1000000000000:
            unresolved_structures.add(loc_id)

    if unresolved_structures:
        characters = list(user.characters.all())
        for character in characters:
            if not unresolved_structures:
                break
            token = get_valid_token(character)
            if not token:
                continue
            for struct_id in list(unresolved_structures):
                try:
                    data = get_structure_info(struct_id, token)
                    name = data.get("name", "")
                    if name:
                        cache.set(f"esi_locname_{struct_id}", name, 3600)
                        results[struct_id] = name
                        unresolved_structures.discard(struct_id)
                except Exception:
                    continue

    still_missing = location_ids - set(results.keys())
    if still_missing:
        for r in resolve_universe_names(still_missing):
            name = r.get("name", "")
            if name:
                rid = r["id"]
                cache.set(f"esi_locname_{rid}", name, 86400)
                results[rid] = name

    return results
