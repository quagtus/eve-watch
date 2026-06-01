"""Dashboard HTMX widgets: wealth summary, server status, cache clear."""
import logging
from datetime import datetime, timezone

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import HttpResponse
from django.views.decorators.http import require_POST

from apps.characters.services import get_character_wallet_balance, get_server_status, get_valid_token

logger = logging.getLogger(__name__)


@login_required
def dashboard_summary(request):
    """HTMX partial: total ISK wealth across all characters."""
    characters = list(request.user.characters.all())
    total_isk = 0.0
    char_count = 0

    for character in characters:
        token = get_valid_token(character)
        if not token:
            continue
        try:
            balance = get_character_wallet_balance(character.character_id, token)
            total_isk += balance
            char_count += 1
        except Exception:
            logger.exception("Summary wallet fetch failed for %s", character.character_name)

    formatted = f"{total_isk:,.0f}".replace(",", " ")
    return HttpResponse(f'<div class="flex flex-col gap-3">'
                        f'<div class="flex items-center gap-2">'
                        f'<div class="w-6 h-6 rounded-md bg-[var(--eve-accent-dim)] flex items-center justify-center">'
                        f'<span class="material-icons text-sm text-eve-accent">account_balance</span>'
                        f'</div>'
                        f'<span class="text-[10px] font-semibold uppercase tracking-widest text-eve-muted font-mono">Total Wealth</span>'
                        f'</div>'
                        f'<div class="text-[15px] font-semibold font-mono text-eve-accent tracking-tight">{formatted} ISK</div>'
                        f'<div class="text-[10px] text-eve-muted font-mono">'
                        f'across {char_count} pilot{"s" if char_count != 1 else ""}'
                        f'</div>'
                        f'</div>')


def server_status(request):
    """HTMX partial: Tranquility server status indicator with EVE Time."""
    status = get_server_status()
    online = status.get("online", False) if status else False
    players = status.get("players", 0) if status else 0
    eve_time = datetime.now(timezone.utc).strftime("%H:%M")

    if online:
        formatted = f"{players:,}".replace(",", " ")
        dot_class = "bg-eve-positive"
        detail = f'<span class="text-[10px] text-eve-muted">{formatted} pilots online</span>'
    else:
        dot_class = "bg-eve-negative"
        detail = '<span class="text-[10px] text-eve-negative">Offline</span>'

    return HttpResponse(
        f'<span class="w-2 h-2 rounded-full {dot_class} flex-shrink-0"></span>'
        f'<div class="flex flex-col min-w-0">'
        f'<span class="text-[10px] font-semibold uppercase tracking-wider text-eve-muted font-mono">Tranquility</span>'
        f'{detail}'
        f'</div>'
        f'<span class="text-[10px] font-mono text-eve-muted ml-auto" title="EVE Time (UTC)">{eve_time}</span>'
    )


@staff_member_required
@require_POST
def clear_cache(request):
    """Clear all server-side caches (Redis, Django cache framework)."""
    cache.clear()
    logger.info("Cache cleared by %s", request.user.username)
    return HttpResponse(
        '<span class="material-icons text-sm text-eve-positive">check</span>'
        '<span class="text-[10px] text-eve-positive">Cache cleared</span>'
    )
