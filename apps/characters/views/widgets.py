"""Small HTMX header widgets: wallet balance, skill queue, location."""
import logging

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.universe.models import EveType

from .. import services
from ..helpers import get_character_and_token

logger = logging.getLogger(__name__)


@login_required
def character_wallet(request, character_id):
    """HTMX partial: fetch wallet balance from ESI."""
    character, token = get_character_and_token(request, character_id)

    if not token:
        return HttpResponse('<span class="material-icons text-base text-eve-muted flex-shrink-0">account_balance_wallet</span>'
                            '<span class="text-xs font-medium text-eve-muted">Login expired</span>')

    try:
        balance = services.get_character_wallet_balance(character_id, token)
        formatted = f"{balance:,.0f}".replace(",", " ") + " ISK"
    except Exception:
        logger.exception("Wallet fetch failed for %s", character.character_name)
        formatted = "Unavailable"

    return HttpResponse(f'<span class="material-icons text-base text-eve-muted flex-shrink-0">account_balance_wallet</span>'
                        f'<span class="text-xs font-medium">{formatted}</span>')


@login_required
def character_skill_points(request, character_id):
    """HTMX partial: total SP from ESI."""
    character, token = get_character_and_token(request, character_id)

    icon = '<span class="material-icons text-base text-eve-muted flex-shrink-0">stars</span>'

    if not token:
        return HttpResponse(f'{icon}<span class="text-xs font-medium text-eve-muted">Login expired</span>')

    try:
        skills_data = services.get_character_skills(character_id, token)
        total_sp = skills_data.get("total_sp", 0)
        formatted = f"{total_sp:,}".replace(",", " ") + " SP"
    except Exception:
        logger.exception("Skills fetch failed for %s", character.character_name)
        formatted = "Unavailable"

    return HttpResponse(f'{icon}<span class="text-xs font-medium font-mono">{formatted}</span>')


@login_required
def character_skill_queue(request, character_id):
    """HTMX partial: fetch current training skill from ESI."""
    character, token = get_character_and_token(request, character_id)

    def _training_html(text, extra=""):
        return HttpResponse(f'<span class="material-icons text-base text-eve-muted flex-shrink-0">school</span>'
                            f'<div class="flex flex-col min-w-0">'
                            f'<span class="text-xs font-medium text-eve-muted">{text}</span>{extra}</div>')

    if not token:
        return _training_html("Login expired")

    try:
        queue = services.get_character_skillqueue(character_id, token)
        if not queue:
            return _training_html("No skill training")

        now = timezone.now()
        current = None
        for entry in queue:
            finish = entry.get("finish_date")
            if not finish:
                # Paused queue — show skill name without countdown
                current = entry
                break
            finish_dt = parse_datetime(finish)
            if finish_dt and finish_dt > now:
                current = entry
                break

        if not current:
            return _training_html("No skill training")

        skill_name = f"Skill #{current['skill_id']}"
        try:
            skill_name = EveType.objects.get(type_id=current["skill_id"]).name
        except EveType.DoesNotExist:
            pass

        level = current.get("finished_level", "?")
        finish_iso = current.get("finish_date", "")

        html = (f'<span class="material-icons text-base text-eve-muted flex-shrink-0">school</span>'
                f'<div class="flex flex-col min-w-0">'
                f'<span class="text-xs font-medium">{skill_name} {level}')
        if finish_iso:
            html += (f'&nbsp;- <span class="eve-countdown text-muted" '
                     f'data-finish="{finish_iso}"></span>')
        else:
            html += '&nbsp;- <span class="text-eve-warning">Paused</span>'
        html += '</span></div>'
        return HttpResponse(html)
    except Exception:
        logger.exception("Skill queue fetch failed for %s", character.character_name)
        return _training_html("Unavailable")


@login_required
def character_location(request, character_id):
    """HTMX partial: fetch character location from ESI."""
    character, token = get_character_and_token(request, character_id)

    icon = '<span class="material-icons text-base text-eve-muted flex-shrink-0">location_on</span>'

    if not token:
        return HttpResponse(f'{icon}<div class="flex flex-col min-w-0">'
                            '<span class="text-xs font-medium text-eve-muted">Login expired</span></div>')

    try:
        loc = services.get_character_location(character_id, token)

        system_id = loc.get("solar_system_id")
        system_name = f"System #{system_id}"
        if system_id:
            try:
                system_name = services.get_system_info(system_id).get("name", system_name)
            except Exception:
                pass

        station_name = ""
        station_id = loc.get("station_id")
        structure_id = loc.get("structure_id")
        dock_id = station_id or structure_id
        if dock_id:
            station_name = services.resolve_location_name(dock_id, token, system_name=system_name)

        location_text = system_name
        sub_text = ""
        if station_name:
            sub_text = f'<span class="text-[10px] text-eve-muted truncate">{station_name}</span>'

    except Exception:
        logger.exception("Location fetch failed for %s", character.character_name)
        location_text = "Unavailable"
        sub_text = ""

    return HttpResponse(f'{icon}<div class="flex flex-col min-w-0">'
                        f'<span class="text-xs font-medium">{location_text}</span>'
                        f'{sub_text}</div>')
