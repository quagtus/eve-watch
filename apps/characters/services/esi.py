import functools
import logging

import requests
from django.core.cache import cache

logger = logging.getLogger(__name__)

ESI_BASE = "https://esi.evetech.net/latest"
ESI_DATASOURCE = {"datasource": "tranquility"}


def esi_get(path, token=None, params=None):
    """Make an authenticated GET request to ESI."""
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    p = dict(ESI_DATASOURCE)
    if params:
        p.update(params)
    resp = requests.get(f"{ESI_BASE}{path}", headers=headers, params=p, timeout=15)
    resp.raise_for_status()
    return resp.json()


def get_server_status():
    """Fetch Tranquility server status from ESI.

    Returns {"players": int, "server_version": str, "start_time": str}
    or None if offline/unreachable. Cached for 60 seconds.
    """
    cache_key = "eve_server_status"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        resp = requests.get(f"{ESI_BASE}/status/", params=ESI_DATASOURCE, timeout=5, )
        if resp.status_code == 200:
            data = resp.json()
            data["online"] = True
            cache.set(cache_key, data, 60)
            return data
    except Exception:
        pass

    offline = {"online": False, "players": 0}
    cache.set(cache_key, offline, 60)
    return offline


def is_server_online():
    """Check if Tranquility is online. Cached."""
    status = get_server_status()
    return status.get("online", False) if status else False


def skip_if_server_offline(reason):
    """Decorator for Celery tasks: returns early when Tranquility is offline.

    Usage:
        @shared_task(...)
        @skip_if_server_offline("contract check")
        def check_contracts():
            ...
    """

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            if not is_server_online():
                logger.info("Tranquility offline — skipping %s", reason)
                return None
            return fn(*args, **kwargs)

        return wrapper

    return decorator
