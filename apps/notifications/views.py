import logging
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from apps.characters.helpers import get_character
from .models import (EVENT_TYPE_CHOICES, NotificationChannel, NotificationLog, NotificationPreference, )
from .services import dispatch_notification

logger = logging.getLogger(__name__)


def _status(message, kind="positive"):
    """HTMX response: small inline status pill (positive/negative/warning/text)."""
    return HttpResponse(f'<span class="text-xs text-eve-{kind}">{message}</span>')


@login_required
def notification_settings(request, character_id):
    """Full page: notification settings for a character."""
    character = get_character(request, character_id)

    # Ensure all event preferences exist with defaults
    for event_code, _label in EVENT_TYPE_CHOICES:
        NotificationPreference.objects.get_or_create(character=character,
                event_type=event_code,
                defaults={"is_enabled": False, "advance_minutes": 30}, )

    channels = NotificationChannel.objects.filter(character=character)
    preferences = NotificationPreference.objects.filter(character=character).order_by("event_type")
    recent_logs = NotificationLog.objects.filter(character=character)[:25]

    ntfy_channel = channels.filter(channel_type="ntfy").first()
    discord_channel = channels.filter(channel_type="discord").first()

    return render(request,
                  "notifications/settings.html",
                  {
                      "character": character,
                      "ntfy_channel": ntfy_channel,
                      "discord_channel": discord_channel,
                      "preferences": preferences,
                      "recent_logs": recent_logs, })


@login_required
@require_POST
def save_channel(request, character_id):
    """HTMX: save a notification channel configuration."""
    character = get_character(request, character_id)
    channel_type = request.POST.get("channel_type")

    if channel_type == "ntfy":
        ntfy_server = request.POST.get("ntfy_server", "https://ntfy.sh").strip()
        ntfy_topic = request.POST.get("ntfy_topic", "").strip()
        is_active = request.POST.get("is_active") == "on"

        if not ntfy_topic:
            return _status("Topic is required", "negative")

        NotificationChannel.objects.update_or_create(character=character,
                channel_type="ntfy",
                defaults={"ntfy_server": ntfy_server or "https://ntfy.sh", "ntfy_topic": ntfy_topic, "is_active": is_active, }, )
    elif channel_type == "discord":
        webhook_url = request.POST.get("discord_webhook_url", "").strip()
        is_active = request.POST.get("is_active") == "on"

        if not webhook_url:
            return _status("Webhook URL is required", "negative")

        NotificationChannel.objects.update_or_create(character=character,
                channel_type="discord",
                defaults={"discord_webhook_url": webhook_url, "is_active": is_active, }, )

    return _status("Saved")


@login_required
@require_POST
def save_preferences(request, character_id):
    """HTMX: save notification preferences."""
    character = get_character(request, character_id)

    for event_code, _label in EVENT_TYPE_CHOICES:
        is_enabled = request.POST.get(f"pref_{event_code}") == "on"
        advance_minutes = request.POST.get(f"advance_{event_code}", 30)
        try:
            advance_minutes = int(advance_minutes)
        except (ValueError, TypeError):
            advance_minutes = 30

        NotificationPreference.objects.update_or_create(character=character,
                event_type=event_code,
                defaults={"is_enabled": is_enabled, "advance_minutes": advance_minutes, }, )

    return _status("Preferences saved")


@login_required
@require_POST
def test_notification(request, character_id):
    """HTMX: send a test notification through all active channels."""
    character = get_character(request, character_id)
    channels = NotificationChannel.objects.filter(character=character, is_active=True)

    if not channels.exists():
        return _status("No active channels configured", "warning")

    results = []
    for channel in channels:
        success, error = dispatch_notification(channel,
                title="EVE Dashboard Test",
                message=f"Test notification for {character.character_name}. If you see this, notifications are working!", )
        if success:
            results.append(f"{channel.get_channel_type_display()}: OK")
        else:
            results.append(f"{channel.get_channel_type_display()}: Failed - {error}")

    return _status("<br>".join(results), "text")


@login_required
@require_POST
def delete_channel(request, character_id, channel_type):
    """HTMX: delete a notification channel."""
    character = get_character(request, character_id)
    NotificationChannel.objects.filter(character=character, channel_type=channel_type).delete()

    response = HttpResponse(status=200)
    response["HX-Redirect"] = f"/characters/{character_id}/notifications/"
    return response
