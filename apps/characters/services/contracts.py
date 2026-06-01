from .esi import esi_get


def get_character_contracts(character_id, token, page=1):
    """Fetch character contracts."""
    return esi_get(f"/characters/{character_id}/contracts/", token, {"page": page})


def get_contract_items(character_id, contract_id, token):
    """Fetch items in a contract."""
    return esi_get(f"/characters/{character_id}/contracts/{contract_id}/items/", token)


def get_contract_bids(character_id, contract_id, token):
    """Fetch bids on an auction contract."""
    return esi_get(f"/characters/{character_id}/contracts/{contract_id}/bids/", token)
