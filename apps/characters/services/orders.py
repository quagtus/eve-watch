"""Character market orders: active + history."""
from .esi import esi_get


def get_character_orders(character_id, token):
    """Fetch active market orders for a character."""
    return esi_get(f"/characters/{character_id}/orders/", token)


def get_character_orders_history(character_id, token):
    """Fetch expired/cancelled market order history for a character."""
    return esi_get(f"/characters/{character_id}/orders/history/", token)
