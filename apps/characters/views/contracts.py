"""Contracts list + detail with Jita-based item pricing."""
import logging

from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import render

from apps.core import pricing
from apps.universe.models import EveType

from .. import services
from ..helpers import get_character_and_token
from ..services import resolve_universe_names

logger = logging.getLogger(__name__)


@login_required
def character_contracts_view(request, character_id):
    """Full contracts page with filters."""
    character, token = get_character_and_token(request, character_id)

    context = {
        "character": character,
        "token_valid": token is not None,
        "contracts": [],
        "filter_status": request.GET.get("status", ""),
        "filter_type": request.GET.get("type", ""),
        "statuses": [],
        "types": [], }

    if not token:
        return render(request, "characters/character_contracts.html", context)

    try:
        contracts = services.get_character_contracts(character_id, token)
        if not contracts:
            contracts = []

        contracts.sort(key=lambda c: c.get("date_issued", ""), reverse=True)

        context["statuses"] = sorted({c.get("status", "") for c in contracts if c.get("status")})
        context["types"] = sorted({c.get("type", "") for c in contracts if c.get("type")})

        filter_status = context["filter_status"]
        filter_type = context["filter_type"]

        if filter_status:
            contracts = [c for c in contracts if c.get("status") == filter_status]
        if filter_type:
            contracts = [c for c in contracts if c.get("type") == filter_type]

        context["contracts"] = contracts
    except Exception:
        logger.exception("Contracts fetch failed for %s", character.character_name)

    return render(request, "characters/character_contracts.html", context)


@login_required
def character_contract_detail(request, character_id, contract_id):
    """Contract detail page with items and bids."""
    character, token = get_character_and_token(request, character_id)

    context = {
        "character": character,
        "token_valid": token is not None,
        "contract": None,
        "items": [],
        "bids": [],
        "issuer_name": "",
        "assignee_name": "",
        "acceptor_name": "",
        "start_location_name": "",
        "end_location_name": "",
    }

    if not token:
        return render(request, "characters/character_contract_detail.html", context)

    try:
        contracts = services.get_character_contracts(character_id, token)
        contract = next((c for c in contracts if c.get("contract_id") == contract_id), None)
    except Exception:
        logger.exception("Contracts fetch failed for %s", character.character_name)
        contract = None

    if not contract:
        raise Http404("Contract not found")

    context["contract"] = contract

    ids_to_resolve = set()
    for field in ("issuer_id", "assignee_id", "acceptor_id"):
        val = contract.get(field)
        if val and val > 0:
            ids_to_resolve.add(val)

    if ids_to_resolve:
        try:
            resolved = resolve_universe_names(list(ids_to_resolve))
            name_map = {r["id"]: r["name"] for r in resolved}
        except Exception:
            name_map = {}

        context["issuer_name"] = name_map.get(contract.get("issuer_id"), "")
        context["assignee_name"] = name_map.get(contract.get("assignee_id"), "")
        context["acceptor_name"] = name_map.get(contract.get("acceptor_id"), "")

    for field, ctx_key in [("start_location_id", "start_location_name"), ("end_location_id", "end_location_name")]:
        loc_id = contract.get(field)
        if loc_id:
            try:
                if loc_id < 1000000000000:
                    context[ctx_key] = services.get_station_info(loc_id).get("name", f"Station #{loc_id}")
                else:
                    context[ctx_key] = services.get_structure_info(loc_id, token).get("name", f"Structure #{loc_id}")
            except Exception:
                context[ctx_key] = f"Location #{loc_id}"

    try:
        raw_items = services.get_contract_items(character_id, contract_id, token)
        if raw_items:
            type_ids = {i["type_id"] for i in raw_items}
            known_types = {t.type_id: t for t in EveType.objects.filter(type_id__in=type_ids)}
            price_table = pricing.get_prices(type_ids)

            normalized = [{
                "type_id": item["type_id"],
                "type_name": known_types[item["type_id"]].name if known_types.get(item["type_id"]) else f"Type #{item['type_id']}",
                "icon_url": known_types[item["type_id"]].icon_url if known_types.get(item["type_id"]) else "",
                "quantity": item.get("quantity", 1),
                "is_included": item.get("is_included", True),
                "is_singleton": item.get("is_singleton", False),
                "is_blueprint_copy": item.get("is_blueprint_copy", False),
            } for item in raw_items]

            included, included_total = pricing.enrich_items(
                [i for i in normalized if i["is_included"]],
                side="sell", skip_bpc=True, price_table=price_table,
            )
            requested, requested_total = pricing.enrich_items(
                [i for i in normalized if not i["is_included"]],
                side="sell", skip_bpc=True, price_table=price_table,
            )

            items = sorted(included + requested, key=lambda x: (not x["is_included"], x["type_name"]))
            context["items"] = items

            banner_totals = []
            if included_total:
                banner_totals.append({"label": "Included", "value": included_total, "class": "text-eve-positive"})
            if requested_total:
                banner_totals.append({"label": "Requested", "value": requested_total, "class": "text-eve-warning"})
            context["banner_totals"] = banner_totals

            contract_price = contract.get("price") or 0
            if contract_price and included_total:
                margin = included_total - contract_price
                context["banner_primary"] = {
                    "label": "Margin vs Price",
                    "value": margin,
                    "class": "text-eve-positive" if margin > 0 else "text-eve-negative",
                    "title": "Jita value of included items minus contract price",
                }
    except Exception:
        logger.exception("Contract items fetch failed for contract %s", contract_id)

    if contract.get("type") == "auction":
        try:
            raw_bids = services.get_contract_bids(character_id, contract_id, token)
            if raw_bids:
                bidder_ids = {b["bidder_id"] for b in raw_bids}
                try:
                    resolved = resolve_universe_names(list(bidder_ids))
                    bidder_names = {r["id"]: r["name"] for r in resolved}
                except Exception:
                    bidder_names = {}

                bids = []
                for bid in raw_bids:
                    bids.append({
                        "amount": bid.get("amount", 0),
                        "bidder_name": bidder_names.get(bid["bidder_id"], f"#{bid['bidder_id']}"),
                        "date_bid": bid.get("date_bid", ""),
                    })
                bids.sort(key=lambda x: x["amount"], reverse=True)
                context["bids"] = bids
        except Exception:
            logger.exception("Contract bids fetch failed for contract %s", contract_id)

    return render(request, "characters/character_contract_detail.html", context)
