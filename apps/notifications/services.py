"""Notification dispatch services for ntfy.sh and Discord webhooks."""

import json
import logging

import requests

logger = logging.getLogger(__name__)


def send_ntfy(server_url, topic, title, message, priority="default", tags=None):
    """Send a notification via ntfy.sh.

    Returns (success: bool, error: str).
    """
    url = f"{server_url.rstrip('/')}/{topic}"
    headers = {"Title": title, "Priority": priority, }
    if tags:
        headers["Tags"] = ",".join(tags)
    try:
        resp = requests.post(url, data=message.encode("utf-8"), headers=headers, timeout=10)
        resp.raise_for_status()
        return True, ""
    except requests.RequestException as e:
        error = str(e)
        logger.error("ntfy send failed: %s", error)
        return False, error


def send_discord_webhook(webhook_url, title, message, color=0x00B4FF):
    """Send a notification via Discord webhook.

    Returns (success: bool, error: str).
    """
    payload = {"embeds": [{"title": title, "description": message, "color": color, }], }
    try:
        resp = requests.post(webhook_url, json=payload, headers={"Content-Type": "application/json"}, timeout=10, )
        resp.raise_for_status()
        return True, ""
    except requests.RequestException as e:
        error = str(e)
        logger.error("Discord webhook send failed: %s", error)
        return False, error


def dispatch_notification(channel, title, message):
    """Send notification through a NotificationChannel instance.

    Returns (success: bool, error: str).
    """
    if channel.channel_type == "ntfy":
        return send_ntfy(server_url=channel.ntfy_server, topic=channel.ntfy_topic, title=title, message=message, tags=["eve_online"], )
    elif channel.channel_type == "discord":
        return send_discord_webhook(webhook_url=channel.discord_webhook_url, title=title, message=message, )
    else:
        return False, f"Unknown channel type: {channel.channel_type}"


def send_to_character(character, event_type, event_key, title, message):
    """Send notification through all active channels for a character.

    Handles dedup via event_key and respects notification preferences.
    Returns number of notifications sent.
    """
    from .models import NotificationChannel, NotificationLog, NotificationPreference

    # Check if preference is enabled
    pref = NotificationPreference.objects.filter(character=character, event_type=event_type).first()
    if pref and not pref.is_enabled:
        return 0

    # Dedup: check if we already sent this notification
    if NotificationLog.objects.filter(character=character, event_key=event_key, success=True).exists():
        return 0

    channels = NotificationChannel.objects.filter(character=character, is_active=True)
    sent = 0
    for channel in channels:
        success, error = dispatch_notification(channel, title, message)
        NotificationLog.objects.create(character=character,
                event_type=event_type,
                event_key=event_key,
                title=title,
                message=message,
                channel_type=channel.channel_type,
                success=success,
                error_message=error, )
        if success:
            sent += 1

    return sent
