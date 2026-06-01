import requests

from .esi import esi_get


def get_character_public_info(character_id):
    """Fetch public info (corporation, alliance) from ESI."""
    data = esi_get(f"/characters/{character_id}/")

    result = {"corporation_id": data.get("corporation_id"), "corporation_name": "",
        "alliance_id": data.get("alliance_id"), "alliance_name": "", }

    if result["corporation_id"]:
        try:
            result["corporation_name"] = esi_get(f"/corporations/{result['corporation_id']}/").get("name", "")
        except requests.RequestException:
            pass

    if result["alliance_id"]:
        try:
            result["alliance_name"] = esi_get(f"/alliances/{result['alliance_id']}/").get("name", "")
        except requests.RequestException:
            pass

    return result
