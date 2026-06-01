"""Skill SP math, training time, attributes, clones, implants."""
import math

from .esi import esi_get

SQRT32 = math.sqrt(32)

LEARNING_IMPLANT_SLOTS = {1, 2, 3, 4, 5}


def sp_for_level(rank, level):
    """Calculate cumulative SP required for a skill level."""
    if level <= 0:
        return 0
    return math.ceil(250 * rank * (SQRT32 ** (level - 1)))


def training_time_seconds(sp_needed, primary_attr, secondary_attr):
    """Calculate training time in seconds given SP needed and attributes."""
    sp_per_minute = primary_attr + secondary_attr / 2
    if sp_per_minute <= 0:
        return 0
    return int((sp_needed / sp_per_minute) * 60)


def format_duration(total_seconds):
    """Format seconds into a human-readable duration string."""
    if total_seconds <= 0:
        return "<1m"
    days = total_seconds // 86400
    hours = (total_seconds % 86400) // 3600
    mins = (total_seconds % 3600) // 60
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if mins:
        parts.append(f"{mins}m")
    return " ".join(parts) if parts else "<1m"


def get_character_attributes(character_id, token):
    """Fetch character attributes (intelligence, memory, etc.)."""
    return esi_get(f"/characters/{character_id}/attributes/", token)


def get_character_skills(character_id, token):
    """Fetch character skills summary."""
    return esi_get(f"/characters/{character_id}/skills/", token)


def get_character_skillqueue(character_id, token):
    """Fetch character skill queue."""
    return esi_get(f"/characters/{character_id}/skillqueue/", token)


def get_character_clones(character_id, token):
    """Fetch character clone info (active implants + jump clones)."""
    return esi_get(f"/characters/{character_id}/clones/", token)


def get_character_implants(character_id, token):
    """Fetch active implant type IDs."""
    return esi_get(f"/characters/{character_id}/implants/", token)


def is_learning_implant(eve_type):
    """Check if an EveType is a learning/attribute enhancer implant."""
    if not eve_type:
        return False
    if eve_type.group:
        gname = eve_type.group.name.lower()
        if "attribute enhancer" in gname or "cyber learning" in gname:
            return True
    desc = (eve_type.description or "").lower()
    if any(attr in desc for attr in
           ["perception modifier", "memory modifier", "willpower modifier", "intelligence modifier",
            "charisma modifier"]):
        return True
    if eve_type.category and "implant" in eve_type.category.name.lower():
        if any(attr in desc for attr in ["perception", "memory", "willpower", "intelligence", "charisma"]):
            return True
    return False
