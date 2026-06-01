"""ESI calls + persistence for planetary industry data."""

import logging

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.characters.services import esi_get

logger = logging.getLogger(__name__)


def get_character_planets(character_id, token):
    """Fetch list of character's colony planets from ESI."""
    return esi_get(f"/characters/{character_id}/planets/", token=token)


def get_colony_layout(character_id, planet_id, token):
    """Fetch full colony pin layout from ESI."""
    return esi_get(f"/characters/{character_id}/planets/{planet_id}/", token=token)


def get_planet_name(planet_id):
    """Fetch planet name from ESI universe endpoint."""
    try:
        return esi_get(f"/universe/planets/{planet_id}/").get("name", "")
    except Exception:
        logger.debug("Could not fetch planet name for %s", planet_id)
        return ""


def get_system_name(system_id):
    """Fetch solar system name from ESI universe endpoint."""
    try:
        return esi_get(f"/universe/systems/{system_id}/").get("name", "")
    except Exception:
        logger.debug("Could not fetch system name for %s", system_id)
        return ""


def sync_colonies(character, token):
    """Fetch and persist colony + extractor pin data for a character from ESI."""
    from apps.universe.models import EveType

    from .models import Colony, ExtractorPin

    planets = get_character_planets(character.character_id, token)
    current_planet_ids = set()

    for planet_data in planets:
        planet_id = planet_data["planet_id"]
        current_planet_ids.add(planet_id)

        colony, created = Colony.objects.update_or_create(
            character=character,
            planet_id=planet_id,
            defaults={
                "planet_type": planet_data.get("planet_type", "unknown"),
                "solar_system_id": planet_data.get("solar_system_id", 0),
                "upgrade_level": planet_data.get("upgrade_level", 0),
                "num_pins": planet_data.get("num_pins", 0),
                "last_update": parse_datetime(planet_data["last_update"]) if planet_data.get("last_update") else timezone.now(),
            },
        )

        if not colony.planet_name:
            colony.planet_name = get_planet_name(planet_id)
        if not colony.solar_system_name:
            colony.solar_system_name = get_system_name(colony.solar_system_id)
        if created or not colony.planet_name or not colony.solar_system_name:
            colony.save(update_fields=["planet_name", "solar_system_name"])

        try:
            layout = get_colony_layout(character.character_id, planet_id, token)
        except Exception:
            logger.exception("Failed to fetch layout for planet %s", planet_id)
            continue

        current_pin_ids = set()
        for pin in layout.get("pins", []):
            if not pin.get("extractor_details"):
                continue

            pin_id = pin["pin_id"]
            current_pin_ids.add(pin_id)
            ext = pin["extractor_details"]

            type_ids = [pin.get("type_id"), ext.get("product_type_id")]
            types_map = {t.type_id: t.name for t in EveType.objects.filter(type_id__in=[i for i in type_ids if i])}
            type_name = types_map.get(pin.get("type_id"), "")
            product_name = types_map.get(ext.get("product_type_id"), "")

            ExtractorPin.objects.update_or_create(
                colony=colony,
                pin_id=pin_id,
                defaults={
                    "type_id": pin.get("type_id", 0),
                    "type_name": type_name,
                    "product_type_id": ext.get("product_type_id"),
                    "product_name": product_name,
                    "expiry_time": parse_datetime(pin["expiry_time"]) if pin.get("expiry_time") else None,
                    "install_time": parse_datetime(pin["install_time"]) if pin.get("install_time") else None,
                    "cycle_time": ext.get("cycle_time"),
                    "qty_per_cycle": ext.get("qty_per_cycle"),
                    "head_count": len(ext.get("heads", [])),
                },
            )

        colony.extractors.exclude(pin_id__in=current_pin_ids).delete()

    character.colonies.exclude(planet_id__in=current_planet_ids).delete()
