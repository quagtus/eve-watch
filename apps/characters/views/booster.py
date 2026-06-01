"""Manual booster tracker: start/clear an active booster + expiry timer."""
import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.universe.models import EveType

from ..models import ActiveBooster, EveCharacter

logger = logging.getLogger(__name__)


@login_required
@require_POST
def booster_start(request, character_id):
    """Start (or replace) an active booster on the character."""
    character = get_object_or_404(EveCharacter, character_id=character_id, owner=request.user)

    try:
        booster_type_id = int(request.POST.get("booster_type_id", ""))
        duration_minutes = int(request.POST.get("duration_minutes", "0"))
    except ValueError:
        messages.error(request, "Invalid booster or duration.")
        return redirect("characters:character_detail", character_id=character_id)

    if duration_minutes <= 0:
        messages.error(request, "Duration must be positive.")
        return redirect("characters:character_detail", character_id=character_id)

    booster_type = EveType.objects.filter(type_id=booster_type_id).first()
    if not booster_type:
        messages.error(request, "Unknown booster type.")
        return redirect("characters:character_detail", character_id=character_id)

    expires_at = timezone.now() + timezone.timedelta(minutes=duration_minutes)
    ActiveBooster.objects.update_or_create(
        character=character,
        defaults={"booster_type": booster_type, "expires_at": expires_at, "notified": False},
    )
    messages.success(request, f"Booster '{booster_type.name}' started.")
    return redirect("characters:character_detail", character_id=character_id)


@login_required
@require_POST
def booster_clear(request, character_id):
    """Clear the active booster on the character."""
    character = get_object_or_404(EveCharacter, character_id=character_id, owner=request.user)
    ActiveBooster.objects.filter(character=character).delete()
    messages.success(request, "Active booster cleared.")
    return redirect("characters:character_detail", character_id=character_id)
