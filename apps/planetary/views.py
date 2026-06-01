import logging
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from apps.characters.helpers import get_character_and_token
from . import services
from .models import Colony

logger = logging.getLogger(__name__)


@login_required
def planetary_overview(request, character_id):
    """Full page: planetary industry overview for a character."""
    character, token = get_character_and_token(request, character_id)
    token_valid = token is not None

    # Sync from ESI if we have a valid token
    if token_valid:
        try:
            services.sync_colonies(character, token)
        except Exception:
            logger.exception("Colony sync failed for %s", character.character_name)

    colonies = character.colonies.prefetch_related("extractors").all()
    now = timezone.now()

    # Build summary stats
    total_extractors = 0
    active_extractors = 0
    expiring_extractors = 0
    expired_extractors = 0

    for colony in colonies:
        for ext in colony.extractors.all():
            total_extractors += 1
            if ext.status == "active":
                active_extractors += 1
            elif ext.status == "expiring":
                expiring_extractors += 1
            else:
                expired_extractors += 1

    return render(request,
                  "planetary/planetary_overview.html",
                  {
                      "character": character,
                      "token_valid": token_valid,
                      "colonies": colonies,
                      "now": now,
                      "total_extractors": total_extractors,
                      "active_extractors": active_extractors,
                      "expiring_extractors": expiring_extractors,
                      "expired_extractors": expired_extractors, })


@login_required
def colony_detail(request, character_id, planet_id):
    """HTMX partial: colony pin detail."""
    character, _ = get_character_and_token(request, character_id)
    colony = get_object_or_404(Colony, character=character, planet_id=planet_id)
    extractors = colony.extractors.all()

    return render(request, "planetary/partials/colony_detail.html", {"colony": colony, "extractors": extractors, "now": timezone.now(), })


@login_required
def refresh_colonies(request, character_id):
    """HTMX: force refresh colony data from ESI and redirect."""
    character, token = get_character_and_token(request, character_id)
    if token:
        try:
            services.sync_colonies(character, token)
        except Exception:
            logger.exception("Colony refresh failed for %s", character.character_name)

    response = HttpResponse(status=200)
    response["HX-Redirect"] = f"/characters/{character_id}/planets/"
    return response
