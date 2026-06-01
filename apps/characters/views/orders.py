"""Market orders page with active + history toggle and Jita comparison."""
import logging

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from apps.core import pricing
from apps.universe.models import EveType

from .. import services
from ..helpers import get_character_and_token

logger = logging.getLogger(__name__)


@login_required
def character_orders(request, character_id):
    """Character market orders page with active + history toggle."""
    character, token = get_character_and_token(request, character_id)

    filter_tab = request.GET.get("tab", "active")
    filter_query = request.GET.get("q", "").strip()
    filter_side = request.GET.get("side", "")

    context = {
        "character": character,
        "token_valid": token is not None,
        "orders": [],
        "filter_tab": filter_tab,
        "filter_query": filter_query,
        "filter_side": filter_side,
        "total_buy": 0,
        "total_sell": 0,
        "active_count": 0,
    }

    if not token:
        return render(request, "characters/character_orders.html", context)

    try:
        if filter_tab == "history":
            raw = services.get_character_orders_history(character_id, token)
        else:
            raw = services.get_character_orders(character_id, token)
    except Exception:
        logger.exception("Market orders fetch failed for %s", character.character_name)
        return render(request, "characters/character_orders.html", context)

    type_ids = {o["type_id"] for o in raw}
    known_types = {t.type_id: t for t in EveType.objects.filter(type_id__in=type_ids)}
    jita_prices = pricing.get_prices(type_ids)

    location_ids = {o.get("location_id") for o in raw if o.get("location_id")}
    resolved_locations = services.resolve_location_names_for_user(location_ids, request.user)

    orders = []
    total_buy = 0
    total_sell = 0

    for o in raw:
        eve_type = known_types.get(o["type_id"])
        type_name = eve_type.name if eve_type else f"Type #{o['type_id']}"
        icon_url = eve_type.icon_url if eve_type else ""
        is_buy = o.get("is_buy_order", False)
        price = o.get("price", 0)
        vol_remain = o.get("volume_remain", 0)
        vol_total = o.get("volume_total", 0)
        escrow = o.get("escrow", 0)
        location_name = resolved_locations.get(o.get("location_id"), "Unknown")
        issued = o.get("issued", "")
        state = o.get("state", "active") if filter_tab == "history" else "active"

        order_total = price * vol_remain

        if is_buy:
            total_buy += order_total
        else:
            total_sell += order_total

        jita_ref = pricing.unit_price(jita_prices, o["type_id"], "buy" if is_buy else "sell")
        price_delta_pct = pricing.delta_pct(price, jita_ref)

        orders.append({
            "order_id": o.get("order_id"),
            "type_name": type_name,
            "icon_url": icon_url,
            "is_buy": is_buy,
            "price": price,
            "volume_remain": vol_remain,
            "volume_total": vol_total,
            "escrow": escrow,
            "order_total": order_total,
            "location": location_name,
            "issued": issued[:16] if issued else "",
            "duration": o.get("duration", 0),
            "min_volume": o.get("min_volume", 1),
            "range": o.get("range", ""),
            "state": state,
            "jita_price": jita_ref,
            "price_delta_pct": price_delta_pct,
        })

    if filter_query:
        q = filter_query.lower()
        orders = [o for o in orders if q in o["type_name"].lower() or q in o["location"].lower()]

    if filter_side == "buy":
        orders = [o for o in orders if o["is_buy"]]
    elif filter_side == "sell":
        orders = [o for o in orders if not o["is_buy"]]

    orders.sort(key=lambda o: o["issued"], reverse=True)

    context["orders"] = orders
    context["total_buy"] = total_buy
    context["total_sell"] = total_sell
    context["active_count"] = len(orders)

    return render(request, "characters/character_orders.html", context)
