"""Janice market pricing client with Redis caching.

The Janice API is documented in docs/janice.json. We use the batch `/pricer`
POST endpoint (one type_id per line) to fetch prices in a single call.
Prices are cached in Redis to avoid hammering the upstream.
"""
import logging

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

_CACHE_PREFIX = "janice:price"


def _cache_key(type_id: int, market_id: int) -> str:
    return f"{_CACHE_PREFIX}:{market_id}:{type_id}"


def get_prices(type_ids, market_id: int | None = None) -> dict[int, dict]:
    """Fetch immediate prices for a list of type_ids.

    Returns a dict of ``{type_id: {"sell": float, "buy": float, "split": float}}``.
    Missing entries mean Janice had no data (unpublished types, pirate faction
    BPCs, etc.) — callers should treat as 0 ISK.

    Cached per type per market in Redis. When the API key is not configured
    or the upstream fails, an empty dict is returned and the caller falls
    back to "no price shown".
    """
    type_ids = [int(t) for t in type_ids if t]
    if not type_ids:
        return {}

    market_id = market_id or settings.JANICE_MARKET_ID
    api_key = settings.JANICE_API_KEY
    result: dict[int, dict] = {}

    # ── Cache lookup ──
    missing: list[int] = []
    for tid in set(type_ids):
        cached = cache.get(_cache_key(tid, market_id))
        if cached is not None:
            result[tid] = cached
        else:
            missing.append(tid)

    if not missing:
        return result
    if not api_key:
        logger.debug("JANICE_API_KEY not set; skipping price fetch for %d types", len(missing))
        return result

    # ── Batch fetch ──
    batch_size = settings.JANICE_BATCH_SIZE
    for start in range(0, len(missing), batch_size):
        chunk = missing[start:start + batch_size]
        try:
            data = _fetch_batch(chunk, market_id, api_key)
        except Exception:
            logger.exception("Janice batch fetch failed (%d items)", len(chunk))
            continue

        ttl = settings.JANICE_CACHE_TTL
        seen: set[int] = set()
        for row in data:
            tid = (row.get("itemType") or {}).get("eid")
            if not tid:
                continue
            prices = row.get("immediatePrices") or {}
            entry = {
                "sell": float(prices.get("sellPrice") or 0),
                "buy": float(prices.get("buyPrice") or 0),
                "split": float(prices.get("splitPrice") or 0),
            }
            result[tid] = entry
            cache.set(_cache_key(tid, market_id), entry, ttl)
            seen.add(tid)

        # Cache the absence too, so we don't re-ask every request
        for tid in chunk:
            if tid not in seen:
                empty = {"sell": 0.0, "buy": 0.0, "split": 0.0}
                cache.set(_cache_key(tid, market_id), empty, ttl)
                result[tid] = empty

    return result


def _fetch_batch(type_ids: list[int], market_id: int, api_key: str) -> list[dict]:
    """POST /pricer with one type_id per line."""
    url = f"{settings.JANICE_API_BASE_URL}/pricer"
    body = "\n".join(str(tid) for tid in type_ids)
    headers = {
        "X-ApiKey": api_key,
        "Content-Type": "text/plain",
        "Accept": "application/json",
    }
    response = requests.post(
        url,
        params={"market": market_id},
        data=body.encode("utf-8"),
        headers=headers,
        timeout=15,
    )
    response.raise_for_status()
    return response.json() or []


def unit_price(price_table: dict, type_id, side: str = "sell") -> float:
    """Extract a single side's price from a pre-fetched price_table.

    `side` is "sell", "buy", or "split". Missing entries return 0.0.
    """
    entry = price_table.get(int(type_id)) or {}
    return float(entry.get(side) or 0)


def enrich_items(
    items,
    side: str = "sell",
    skip_bpc: bool = False,
    market_id: int | None = None,
    price_table: dict | None = None,
):
    """Annotate items with ``unit_price`` and ``line_total`` fields.

    Each input item is a dict with at least ``type_id``; ``quantity`` defaults
    to 1 and ``is_blueprint_copy`` (when ``skip_bpc=True``) zeroes the price
    since Janice would otherwise return the BPO value.

    Returns ``(enriched_list, total)`` — a new list of item dicts copied with
    price fields added, plus the summed ``line_total``.

    Pass ``price_table`` to reuse a batch fetched elsewhere; otherwise the
    function fetches the needed type_ids on demand.
    """
    items = list(items)
    if not items:
        return [], 0.0

    if price_table is None:
        price_table = get_prices(
            [i["type_id"] for i in items if i.get("type_id")],
            market_id=market_id,
        )

    enriched = []
    total = 0.0
    for item in items:
        out = dict(item)
        tid = item.get("type_id")
        qty = int(item.get("quantity") or 1)
        if skip_bpc and item.get("is_blueprint_copy"):
            out["unit_price"] = 0.0
            out["line_total"] = 0.0
        else:
            u = unit_price(price_table, tid, side) if tid else 0.0
            out["unit_price"] = u
            out["line_total"] = u * qty
            total += out["line_total"]
        enriched.append(out)

    return enriched, total


def delta_pct(price: float, reference: float) -> float | None:
    """Percentage difference of ``price`` from ``reference``.

    Returns None when the reference is zero/missing so callers can render "—".
    """
    if not reference or not price:
        return None
    return (price - reference) / reference * 100
