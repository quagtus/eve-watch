"""Character asset browser with tree-grouped locations and filters."""
import logging

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from apps.universe.models import EveType

from .. import services
from ..helpers import get_character_and_token

logger = logging.getLogger(__name__)


@login_required
def character_assets_view(request, character_id):
    """Full asset browser with search, location and category filters."""
    character, token = get_character_and_token(request, character_id)

    context = {
        "character": character,
        "token_valid": token is not None,
        "location_groups": [],
        "total_items": 0,
        "total_quantity": 0,
        "filter_query": request.GET.get("q", ""),
        "filter_location": request.GET.get("location", ""),
        "filter_category": request.GET.get("category", ""),
        "locations": [],
        "categories": [],
    }

    if not token:
        return render(request, "characters/character_assets.html", context)

    try:
        raw_assets = services.get_character_assets(character_id, token)
    except Exception:
        logger.exception("Assets fetch failed for %s", character.character_name)
        return render(request, "characters/character_assets.html", context)

    if not raw_assets:
        return render(request, "characters/character_assets.html", context)

    type_ids = {a["type_id"] for a in raw_assets}
    known_types = {t.type_id: t for t in EveType.objects.filter(type_id__in=type_ids).select_related("group", "category")}

    # Resolve all location names (NPC stations, player structures)
    # Uses all character tokens from this user — different characters may have
    # access to different player structures.
    location_ids = set()
    for a in raw_assets:
        if a.get("location_type") == "station":
            location_ids.add(a["location_id"])
        elif a.get("location_type") == "other" and a["location_id"] > 1000000000000:
            location_ids.add(a["location_id"])
    resolved = services.resolve_location_names_for_user(location_ids, request.user)
    station_names = {loc_id: resolved.get(loc_id, f"Location #{loc_id}") for loc_id in location_ids}

    # Custom names for singleton items (named ships, containers)
    singleton_ids = [a["item_id"] for a in raw_assets if a.get("is_singleton")]
    custom_names = services.get_asset_names(character_id, token, singleton_ids)

    item_id_set = {a["item_id"] for a in raw_assets}
    item_by_id = {a["item_id"]: a for a in raw_assets}

    all_categories = set()
    all_locations = {}
    enriched = {}

    for a in raw_assets:
        eve_type = known_types.get(a["type_id"])
        type_name = eve_type.name if eve_type else f"Type #{a['type_id']}"
        category_name = eve_type.category.name if eve_type and eve_type.category else "Unknown"
        group_name = eve_type.group.name if eve_type and eve_type.group else "Unknown"
        custom_name = custom_names.get(a["item_id"], "")
        display_name = custom_name if custom_name else type_name
        all_categories.add(category_name)

        is_in_container = a["location_id"] in item_id_set

        # Walk up to the top-level location for grouping and filtering
        loc_id = a["location_id"]
        depth = 0
        while loc_id in item_by_id and depth < 10:
            loc_id = item_by_id[loc_id]["location_id"]
            depth += 1
        loc_name = station_names.get(loc_id, f"Location #{loc_id}")
        all_locations[loc_id] = loc_name

        enriched[a["item_id"]] = {
            "item_id": a["item_id"],
            "type_id": a["type_id"],
            "type_name": type_name,
            "display_name": display_name,
            "custom_name": custom_name,
            "icon_url": eve_type.icon_url if eve_type else "",
            "quantity": a.get("quantity", 1),
            "top_location_id": loc_id,
            "top_location_name": loc_name,
            "parent_id": a["location_id"] if is_in_container else None,
            "location_flag": a.get("location_flag", ""),
            "category": category_name,
            "group": group_name,
            "is_singleton": a.get("is_singleton", False),
            "is_blueprint_copy": a.get("is_blueprint_copy", False),
            "children": [],
        }

    for item in enriched.values():
        parent_id = item["parent_id"]
        if parent_id and parent_id in enriched:
            enriched[parent_id]["children"].append(item)

    filter_query = context["filter_query"].lower()
    filter_location = context["filter_location"]
    filter_category = context["filter_category"]

    def matches_filter(item):
        if filter_query:
            if not (filter_query in item["type_name"].lower() or
                    filter_query in item["display_name"].lower() or
                    filter_query in item["group"].lower()):
                return False
        if filter_category and item["category"] != filter_category:
            return False
        return True

    def tree_matches(item):
        """An item passes if it matches or any descendant matches."""
        if matches_filter(item):
            return True
        return any(tree_matches(c) for c in item["children"])

    top_items = [item for item in enriched.values() if item["parent_id"] is None]

    if filter_location:
        top_items = [item for item in top_items if str(item["top_location_id"]) == filter_location]

    if filter_query or filter_category:
        top_items = [item for item in top_items if tree_matches(item)]

    loc_groups = {}
    for item in top_items:
        key = item["top_location_id"]
        if key not in loc_groups:
            loc_groups[key] = {"location_id": key, "location_name": item["top_location_name"],
                               "items": [], "total_quantity": 0}
        loc_groups[key]["items"].append(item)
        loc_groups[key]["total_quantity"] += item["quantity"]

    for lg in loc_groups.values():
        lg["items"].sort(key=lambda x: (not x["children"], x["display_name"].lower()))
        for item in lg["items"]:
            item["children"].sort(key=lambda x: x["display_name"].lower())

    location_groups = sorted(loc_groups.values(), key=lambda g: g["location_name"])

    total_items = sum(len(lg["items"]) for lg in location_groups)
    total_quantity = sum(lg["total_quantity"] for lg in location_groups)

    context["location_groups"] = location_groups
    context["total_items"] = total_items
    context["total_quantity"] = total_quantity
    context["locations"] = sorted(all_locations.items(), key=lambda x: x[1])
    context["categories"] = sorted(all_categories)

    return render(request, "characters/character_assets.html", context)
