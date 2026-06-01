"""Celery tasks for notification event checks and dispatch."""

import logging

from celery import shared_task
from django.utils import timezone

from apps.characters.services import (
    get_valid_token, is_learning_implant, skip_if_server_offline,
    get_character_contracts, get_character_skillqueue, get_character_implants,
)

logger = logging.getLogger(__name__)


@shared_task(name="notifications.check_extractor_events")
@skip_if_server_offline("extractor check")
def check_extractor_events():
    """Check all characters for expiring/expired extractors and send notifications."""
    from apps.characters.models import EveCharacter
    from apps.notifications.models import NotificationPreference
    from apps.notifications.services import send_to_character
    from apps.planetary.models import ExtractorPin

    now = timezone.now()
    # Only check pins expired within the last 2 hours to avoid re-processing old events
    recent_cutoff = now - timezone.timedelta(hours=2)

    characters = EveCharacter.objects.filter(is_active=True)

    for character in characters:
        # Check "extractor_expired" - only recently expired
        expired_pins = ExtractorPin.objects.filter(colony__character=character,
                expiry_time__isnull=False,
                expiry_time__lte=now,
                expiry_time__gte=recent_cutoff, )
        for pin in expired_pins:
            # Use Unix timestamp for consistent event_key (avoids isoformat variations)
            expiry_ts = int(pin.expiry_time.timestamp())
            event_key = f"extractor_expired_{pin.pin_id}_{expiry_ts}"
            product = pin.product_name or f"Type {pin.product_type_id}"
            planet = pin.colony.planet_name or f"Planet {pin.colony.planet_id}"
            send_to_character(character=character,
                    event_type="extractor_expired",
                    event_key=event_key,
                    title=f"Extractor Expired on {planet}",
                    message=(f"{character.character_name}: Extractor for {product} "
                             f"on {planet} ({pin.colony.solar_system_name}) has expired."), )

        # Check "extractor_expiring" (advance warning)
        pref = NotificationPreference.objects.filter(character=character, event_type="extractor_expiring").first()
        advance_minutes = pref.advance_minutes if pref else 30

        threshold = now + timezone.timedelta(minutes=advance_minutes)
        expiring_pins = ExtractorPin.objects.filter(colony__character=character,
                expiry_time__isnull=False,
                expiry_time__gt=now,
                expiry_time__lte=threshold, )
        for pin in expiring_pins:
            expiry_ts = int(pin.expiry_time.timestamp())
            event_key = f"extractor_expiring_{pin.pin_id}_{expiry_ts}"
            product = pin.product_name or f"Type {pin.product_type_id}"
            planet = pin.colony.planet_name or f"Planet {pin.colony.planet_id}"
            remaining = int((pin.expiry_time - now).total_seconds() / 60)
            send_to_character(character=character,
                    event_type="extractor_expiring",
                    event_key=event_key,
                    title=f"Extractor Expiring Soon on {planet}",
                    message=(f"{character.character_name}: Extractor for {product} "
                             f"on {planet} ({pin.colony.solar_system_name}) "
                             f"expires in ~{remaining} minutes."), )


@shared_task(name="notifications.check_contract_events")
@skip_if_server_offline("contract check")
def check_contract_events():
    """Check all characters for contract status changes."""
    from django.utils.dateparse import parse_datetime
    from apps.characters.models import EveCharacter
    from apps.notifications.models import NotificationLog
    from apps.notifications.services import send_to_character

    now = timezone.now()
    recent_cutoff = now - timezone.timedelta(days=30)

    characters = EveCharacter.objects.filter(is_active=True)

    for character in characters:
        token = get_valid_token(character)
        if not token:
            continue

        try:
            contracts = get_character_contracts(character.character_id, token)
        except Exception:
            logger.exception("Contract fetch failed for %s", character.character_name)
            continue

        # Pre-fetch already-notified event_keys for this character to avoid
        # querying the DB for every single contract
        notified_keys = set(NotificationLog.objects.filter(character=character,
                event_type__in=["contract_finished", "contract_expired"],
                success=True, ).values_list("event_key", flat=True))

        for contract in contracts:
            cid = contract.get("contract_id")
            status = contract.get("status", "")
            ctype = contract.get("type", "unknown")

            # Skip contracts issued too long ago
            issued = contract.get("date_issued")
            if issued:
                issued_dt = parse_datetime(issued)
                if issued_dt and issued_dt < recent_cutoff:
                    continue

            if status == "finished":
                event_key = f"contract_finished_{cid}"
                if event_key in notified_keys:
                    continue
                send_to_character(character=character,
                        event_type="contract_finished",
                        event_key=event_key,
                        title="Contract Finished",
                        message=(f"{character.character_name}: {ctype} contract #{cid} "
                                 f"has been completed."), )
            elif status in ("expired", "cancelled", "failed", "rejected"):
                event_key = f"contract_expired_{cid}_{status}"
                if event_key in notified_keys:
                    continue
                send_to_character(character=character,
                        event_type="contract_expired",
                        event_key=event_key,
                        title=f"Contract {status.title()}",
                        message=(f"{character.character_name}: {ctype} contract #{cid} "
                                 f"status changed to {status}."), )


@shared_task(name="notifications.check_skill_events")
@skip_if_server_offline("skill check")
def check_skill_events():
    """Check all characters for completed skills and empty queues."""
    from apps.characters.models import EveCharacter
    from apps.notifications.services import send_to_character

    now = timezone.now()
    characters = EveCharacter.objects.filter(is_active=True)

    for character in characters:
        token = get_valid_token(character)
        if not token:
            continue

        try:
            queue = get_character_skillqueue(character.character_id, token)
        except Exception:
            logger.exception("Skill queue fetch failed for %s", character.character_name)
            continue

        if not queue:
            # Empty queue
            event_key = f"skill_queue_empty_{character.character_id}_{now.date().isoformat()}"
            send_to_character(character=character,
                    event_type="skill_queue_empty",
                    event_key=event_key,
                    title="Skill Queue Empty",
                    message=(f"{character.character_name}: Skill training queue is empty! "
                             f"Add skills to keep training."), )


@shared_task(name="notifications.check_booster_events")
def check_booster_events():
    """Notify characters whose manually-tracked booster has expired."""
    from apps.characters.models import ActiveBooster
    from apps.notifications.services import send_to_character

    now = timezone.now()
    expired = ActiveBooster.objects.filter(
        expires_at__lte=now, notified=False,
    ).select_related("character", "booster_type")

    for ab in expired:
        character = ab.character
        if not character.is_active:
            continue
        expiry_ts = int(ab.expires_at.timestamp())
        event_key = f"booster_expired_{character.character_id}_{expiry_ts}"
        send_to_character(character=character,
                event_type="booster_expired",
                event_key=event_key,
                title="Booster Expired",
                message=(f"{character.character_name}: booster '{ab.booster_type.name}' "
                         f"has worn off."), )
        ab.notified = True
        ab.save(update_fields=["notified"])


@shared_task(name="notifications.check_implant_events")
@skip_if_server_offline("implant check")
def check_implant_events():
    """Check characters (that opted in) for missing learning implants. Runs hourly."""
    from apps.notifications.models import NotificationPreference
    from apps.notifications.services import send_to_character

    now = timezone.now()
    hour_key = now.strftime("%Y-%m-%d-%H")

    enabled_prefs = NotificationPreference.objects.filter(event_type="no_learning_implants", is_enabled=True).select_related("character")

    for pref in enabled_prefs:
        character = pref.character
        if not character.is_active:
            continue

        if "esi-clones.read_implants.v1" not in (character.scopes or ""):
            continue

        token = get_valid_token(character)
        if not token:
            continue

        try:
            implant_ids = get_character_implants(character.character_id, token)
        except Exception:
            logger.exception("Implant fetch failed for %s", character.character_name)
            continue

        has_learning = False
        if implant_ids:
            try:
                from apps.universe.models import EveType
                known = EveType.objects.filter(type_id__in=implant_ids).select_related("group", "category")
                for eve_type in known:
                    if is_learning_implant(eve_type):
                        has_learning = True
                        break
            except Exception:
                logger.exception("Implant type lookup failed")

        if not has_learning:
            event_key = f"no_learning_implants_{character.character_id}_{hour_key}"
            send_to_character(character=character,
                    event_type="no_learning_implants",
                    event_key=event_key,
                    title="No Learning Implants",
                    message=(f"{character.character_name} has no learning implants plugged in. "
                             f"Plug in attribute enhancers to train faster."), )
