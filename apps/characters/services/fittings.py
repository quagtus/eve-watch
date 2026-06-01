"""Character fittings: ESI read/write/delete, slot flag mappings, EFT parser, radial layout."""
import requests
from django.conf import settings

from apps.core import pricing
from apps.universe.models import EveType, EveTypeDogmaAttribute, EveTypeDogmaEffect

from .esi import ESI_BASE, ESI_DATASOURCE, esi_get


def get_character_fittings(character_id, token):
    """Fetch all character fittings."""
    return esi_get(f"/characters/{character_id}/fittings/", token)


def create_character_fitting(character_id, token, fitting_data):
    """Save a new fitting via ESI.

    fitting_data: {"name": str, "description": str, "ship_type_id": int,
                   "items": [{"type_id": int, "flag": int, "quantity": int}]}
    """
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json", }
    resp = requests.post(f"{ESI_BASE}/characters/{character_id}/fittings/", headers=headers, params=ESI_DATASOURCE,
        json=fitting_data, timeout=15, )
    resp.raise_for_status()
    return resp.json()


def delete_character_fitting(character_id, fitting_id, token):
    """Delete a fitting via ESI."""
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.delete(f"{ESI_BASE}/characters/{character_id}/fittings/{fitting_id}/", headers=headers,
        params=ESI_DATASOURCE, timeout=15, )
    resp.raise_for_status()


# Integer flag mapping (used when writing fittings to ESI)
FITTING_FLAG_INT = {"High Slot": [27, 28, 29, 30, 31, 32, 33, 34], "Med Slot": [19, 20, 21, 22, 23, 24, 25, 26],
    "Low Slot": [11, 12, 13, 14, 15, 16, 17, 18], "Rig Slot": [92, 93, 94, 95, 96],
    "Subsystem": [125, 126, 127, 128, 129], "Drone Bay": [87], "Fighter Bay": [158, 159, 160, 161, 162, 163],
    "Service Slot": [164, 165, 166, 167, 168, 169, 170, 171], "Cargo": [5], }

# Reverse lookup: flag → slot category. ESI returns flags as string enums when
# reading fittings ("HiSlot0", "LoSlot3", ...) but accepts integers when
# writing — register both forms so the radial display works regardless of
# whether items came from ESI read or from the EFT parser.
FITTING_FLAG_MAP = {"Cargo": "Cargo", "DroneBay": "Drone Bay", "FighterBay": "Fighter Bay", "Invalid": "Cargo", }
for _i in range(8):
    FITTING_FLAG_MAP[f"HiSlot{_i}"] = "High Slot"
    FITTING_FLAG_MAP[f"MedSlot{_i}"] = "Med Slot"
    FITTING_FLAG_MAP[f"LoSlot{_i}"] = "Low Slot"
    FITTING_FLAG_MAP[f"ServiceSlot{_i}"] = "Service Slot"
for _i in range(5):
    FITTING_FLAG_MAP[f"RigSlot{_i}"] = "Rig Slot"
for _i in range(4):
    FITTING_FLAG_MAP[f"SubSystemSlot{_i}"] = "Subsystem"
for _slot_name, _flag_ints in FITTING_FLAG_INT.items():
    for _f in _flag_ints:
        FITTING_FLAG_MAP[str(_f)] = _slot_name

SLOT_ORDER = ["High Slot", "Med Slot", "Low Slot", "Rig Slot", "Subsystem", "Drone Bay", "Fighter Bay", "Service Slot",
    "Cargo", ]


def build_fitting_radial_context(ship_type_id, raw_items, fitting_info):
    """Build radial display context from ship type and raw ESI items.

    Returns dict with keys: fitting, slots, radial_slots, drone_groups,
    cargo_items, eft_text, ship_price, items_total_price, grand_total_price.
    """
    all_type_ids = {ship_type_id}
    for item in raw_items:
        all_type_ids.add(item["type_id"])
    known_types = {t.type_id: t for t in EveType.objects.filter(type_id__in=all_type_ids)}

    price_table = pricing.get_prices(all_type_ids)

    ship_type = known_types.get(ship_type_id)
    if not fitting_info.get("ship_name"):
        fitting_info["ship_name"] = ship_type.name if ship_type else f"Type #{ship_type_id}"
    fitting_info["ship_icon_url"] = f"{settings.EVE_IMAGE_SERVER}/types/{ship_type_id}/render"

    # Group items by slot category, enriched with Jita prices
    slots = {cat: [] for cat in SLOT_ORDER}
    normalized = []
    for item in raw_items:
        flag = item.get("flag", "Cargo")
        category = FITTING_FLAG_MAP.get(str(flag), "Cargo")
        eve_type = known_types.get(item["type_id"])
        normalized.append(
            {"type_id": item["type_id"], "type_name": eve_type.name if eve_type else f"Type #{item['type_id']}",
                "icon_url": eve_type.icon_url if eve_type else "", "quantity": item.get("quantity", 1), "flag": flag,
                "_category": category, })
    enriched, items_total_price = pricing.enrich_items(normalized, side="sell", price_table=price_table)
    for row in enriched:
        category = row.pop("_category")
        slots.setdefault(category, []).append(row)

    ship_price = pricing.unit_price(price_table, ship_type_id, "sell")

    SLOT_ATTR_MAP = {14: "High Slot", 13: "Med Slot", 12: "Low Slot", 1137: "Rig Slot"}
    ship_slot_counts = {"High Slot": 0, "Med Slot": 0, "Low Slot": 0, "Rig Slot": 0}

    for da in EveTypeDogmaAttribute.objects.filter(eve_type_id=ship_type_id, attribute_id__in=SLOT_ATTR_MAP.keys(), ):
        ship_slot_counts[SLOT_ATTR_MAP[da.attribute_id]] = int(da.value)

    if all(v == 0 for v in ship_slot_counts.values()):
        for cat in ship_slot_counts:
            ship_slot_counts[cat] = len(slots.get(cat, []))

    SLOT_ARCS = {"High Slot": (-40, 40), "Med Slot": (50, 130), "Low Slot": (140, 220), "Rig Slot": (-80, -50), }
    SLOT_CSS = {"High Slot": "high", "Med Slot": "med", "Low Slot": "low", "Rig Slot": "rig"}
    SLOT_SPACING = 10

    radial_slots = []
    for category in ["High Slot", "Med Slot", "Low Slot", "Rig Slot"]:
        count = ship_slot_counts[category]
        if count == 0:
            continue
        arc_start, arc_end = SLOT_ARCS[category]
        filled = slots.get(category, [])
        arc_mid = (arc_start + arc_end) / 2
        total_span = SLOT_SPACING * (count - 1)
        first_angle = arc_mid - total_span / 2
        for i in range(count):
            angle = first_angle + i * SLOT_SPACING
            item = filled[i] if i < len(filled) else None
            radial_slots.append({"angle": round(angle, 1), "css_class": SLOT_CSS[category], "category": category,
                "filled": item is not None, "type_name": item["type_name"] if item else "",
                "icon_url": item["icon_url"] if item else "", "unit_price": item["unit_price"] if item else 0, })

    # Drone bay: group by type
    drone_groups = []
    drone_seen = {}
    for d in slots.get("Drone Bay", []):
        key = d["type_id"]
        if key in drone_seen:
            drone_seen[key]["quantity"] += d["quantity"]
            drone_seen[key]["line_total"] = (drone_seen[key]["unit_price"] * drone_seen[key]["quantity"])
        else:
            entry = {**d}
            drone_seen[key] = entry
            drone_groups.append(entry)

    # EFT format
    ship_name = fitting_info["ship_name"]
    fit_name = fitting_info.get("name", "Unnamed")
    eft_lines = [f"[{ship_name}, {fit_name}]"]
    for cat in SLOT_ORDER:
        items_in_slot = slots.get(cat, [])
        if not items_in_slot:
            continue
        eft_lines.append("")
        for item in items_in_slot:
            if item["quantity"] > 1:
                eft_lines.append(f"{item['type_name']} x{item['quantity']}")
            else:
                eft_lines.append(item["type_name"])

    grand_total_price = ship_price + items_total_price
    return {"fitting": fitting_info, "slots": {k: v for k, v in slots.items() if v}, "radial_slots": radial_slots,
        "drone_groups": drone_groups, "cargo_items": slots.get("Cargo", []), "eft_text": "\n".join(eft_lines),
        "ship_price": ship_price, "items_total_price": items_total_price, "grand_total_price": grand_total_price,
        "banner_totals": [{"label": "Hull", "value": ship_price, "class": ""},
            {"label": "Fittings", "value": items_total_price, "class": ""}, ],
        "banner_primary": {"label": "Total", "value": grand_total_price}, }


def parse_eft_text(eft_text):
    """Parse EFT format text into fitting data.

    Each item's slot is determined by its dogma effects (loPower / medPower /
    hiPower / rigSlot / subSystem). Drones are placed in the drone bay by
    category. Items without a slot effect (charges, ammo, etc.) go to cargo.
    Items are placed top-to-bottom; when a slot on the ship is full, remaining
    items of that type also go to cargo.

    Returns (fitting_data, error).
    """
    SLOT_EFFECT_MAP = {11: "Low Slot", 12: "High Slot", 13: "Med Slot", 2663: "Rig Slot", 3772: "Subsystem", }
    DRONE_CATEGORY_ID = 18

    if not eft_text:
        return None, "Please paste a fitting in EFT format."

    lines = eft_text.splitlines()
    header = lines[0].strip()

    if not header.startswith("[") or not header.endswith("]"):
        return None, "Invalid EFT format. First line must be [Ship Name, Fitting Name]."

    header_content = header[1:-1]
    if "," not in header_content:
        return None, "Invalid EFT header. Expected [Ship Name, Fitting Name]."

    ship_name = header_content.split(",", 1)[0].strip()
    fit_name = header_content.split(",", 1)[1].strip()

    ship_type = EveType.objects.filter(name__iexact=ship_name).first()
    if not ship_type:
        return None, f"Unknown ship type: {ship_name}"

    SLOT_ATTR_MAP = {14: "High Slot", 13: "Med Slot", 12: "Low Slot", 1137: "Rig Slot", 1367: "Subsystem", }
    ship_slot_counts = {v: 0 for v in SLOT_ATTR_MAP.values()}
    for da in EveTypeDogmaAttribute.objects.filter(eve_type_id=ship_type.type_id,
            attribute_id__in=SLOT_ATTR_MAP.keys(), ):
        ship_slot_counts[SLOT_ATTR_MAP[da.attribute_id]] = int(da.value)

    parsed_items = []
    for line in lines[1:]:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith("[empty") or stripped.lower().startswith("[offline"):
            continue
        quantity = 1
        if " x" in stripped:
            parts = stripped.rsplit(" x", 1)
            try:
                quantity = int(parts[1])
                stripped = parts[0]
            except ValueError:
                pass
        parsed_items.append((stripped, quantity))

    all_names = {name for name, _ in parsed_items}
    known_by_name = {}
    for name in all_names:
        eve_type = EveType.objects.filter(name__iexact=name).first()
        if eve_type:
            known_by_name[name.lower()] = eve_type

    for name, _ in parsed_items:
        if name.lower() not in known_by_name:
            return None, f"Unknown item: {name}"

    type_ids = {t.type_id for t in known_by_name.values()}
    type_to_slot = {}
    for tid, eff_id in EveTypeDogmaEffect.objects.filter(eve_type_id__in=type_ids,
            effect_id__in=SLOT_EFFECT_MAP.keys(), ).values_list("eve_type_id", "effect_id"):
        type_to_slot.setdefault(tid, SLOT_EFFECT_MAP[eff_id])

    MODULE_SLOTS = {"High Slot", "Med Slot", "Low Slot", "Rig Slot", "Subsystem"}
    AMMO_CATEGORY_ID = 8
    items = []
    slot_filled = {s: 0 for s in MODULE_SLOTS}
    overflow = []
    no_slot_effect = []

    for name, quantity in parsed_items:
        eve_type = known_by_name[name.lower()]

        if eve_type.category_id == DRONE_CATEGORY_ID:
            items.append(
                {"type_id": eve_type.type_id, "flag": FITTING_FLAG_INT["Drone Bay"][0], "quantity": quantity, })
            continue

        slot = type_to_slot.get(eve_type.type_id)

        # No slot effect → cargo. Charges/ammo (category 8) are expected here;
        # anything else is suspicious — probably means dogma effects weren't imported.
        if slot is None:
            if eve_type.category_id != AMMO_CATEGORY_ID:
                no_slot_effect.append(name)
            items.append({"type_id": eve_type.type_id, "flag": FITTING_FLAG_INT["Cargo"][0], "quantity": quantity, })
            continue

        max_slots = ship_slot_counts.get(slot, 0)
        if slot_filled[slot] < max_slots:
            flag_list = FITTING_FLAG_INT[slot]
            flag = flag_list[min(slot_filled[slot], len(flag_list) - 1)]
            items.append({"type_id": eve_type.type_id, "flag": flag, "quantity": quantity, })
            slot_filled[slot] += 1
        else:
            overflow.append(f"{name} ({slot} full)")
            items.append({"type_id": eve_type.type_id, "flag": FITTING_FLAG_INT["Cargo"][0], "quantity": quantity, })

    warnings = []
    if no_slot_effect:
        unique = sorted(set(no_slot_effect))
        warnings.append(f"No slot dogma effect for: {', '.join(unique[:5])}"
                        f"{' …' if len(unique) > 5 else ''}. "
                        f"Run: python manage.py check_slot_effects")
    if overflow:
        warnings.append(f"Overflowed to cargo: {', '.join(overflow[:5])}")
    warning = " | ".join(warnings)

    return {"name": fit_name, "description": "", "ship_type_id": ship_type.type_id, "ship_name": ship_type.name,
        "items": items, "warning": warning, }, None
