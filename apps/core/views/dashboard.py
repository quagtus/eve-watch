"""Main dashboard landing page."""
from django.shortcuts import render

from ..services import build_character_groups


def dashboard(request):
    """Main dashboard landing page."""
    ctx = {}
    if request.user.is_authenticated:
        all_chars = list(request.user.characters.all())
        grouped, ungrouped = build_character_groups(request.user, all_chars)
        ctx = {
            "characters": all_chars,
            "grouped_characters": grouped,
            "ungrouped": ungrouped,
            "has_groups": bool(grouped),
        }

    return render(request, "core/dashboard.html", ctx)
