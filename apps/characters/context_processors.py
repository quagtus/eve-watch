from django.utils.functional import SimpleLazyObject


def active_character(request):
    """Add the active character and character list to template context."""
    empty = {
        "active_character": None, "user_characters": [],
        "nav_skill_plans": [], "nav_grouped_characters": [],
        "nav_ungrouped": [], "nav_has_groups": False,
        "server_status": SimpleLazyObject(_load_server_status),
    }
    if not request.user.is_authenticated:
        return empty

    characters = list(request.user.characters.all())
    active_id = request.session.get("active_character_id")

    active = None
    if active_id:
        active = next((c for c in characters if c.character_id == active_id), None)
    if not active and characters:
        active = characters[0]
        request.session["active_character_id"] = active.character_id

    def _load_skill_plans():
        from apps.planner.models import SkillPlan
        return list(SkillPlan.objects.filter(owner=request.user).order_by("-updated_at")[:10])

    def _load_nav_data():
        from apps.core.services import build_character_groups
        return build_character_groups(request.user, characters)

    # Single lazy load — evaluated once, shared across all three nav variables
    _nav = SimpleLazyObject(_load_nav_data)

    return {
        "active_character": active,
        "user_characters": characters,
        "nav_skill_plans": SimpleLazyObject(_load_skill_plans),
        "nav_grouped_characters": SimpleLazyObject(lambda: _nav[0]),
        "nav_ungrouped": SimpleLazyObject(lambda: _nav[1]),
        "nav_has_groups": SimpleLazyObject(lambda: len(_nav[0]) > 0),
        "server_status": SimpleLazyObject(_load_server_status),
    }


def _load_server_status():
    """Load EVE server status (cached in services layer)."""
    try:
        from apps.characters.services import get_server_status
        return get_server_status()
    except Exception:
        return {"online": False, "players": 0}
