"""Shared business logic for the core app."""
from .models import CharacterGroup


def build_character_groups(user, characters):
    """Return (grouped, ungrouped) for a user's characters.

    grouped: list of {"group": CharacterGroup, "characters": [EveCharacter]}
    ungrouped: list of EveCharacter not assigned to any group.

    Used by both the dashboard view and the side-nav context processor —
    keep the shapes stable for both.
    """
    groups = CharacterGroup.objects.filter(owner=user).prefetch_related(
        "memberships__character",
    )
    grouped = []
    grouped_ids = set()
    for group in groups:
        members = list(group.memberships.all())
        grouped_ids.update(m.character_id for m in members)
        grouped.append({
            "group": group,
            "characters": [m.character for m in members],
        })
    ungrouped = [c for c in characters if c.character_id not in grouped_ids]
    return grouped, ungrouped
