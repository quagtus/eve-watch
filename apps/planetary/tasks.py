"""Celery tasks for planetary industry data refresh."""

import logging

from celery import shared_task

from apps.characters.services import skip_if_server_offline

logger = logging.getLogger(__name__)


@shared_task(name="planetary.refresh_all_colonies")
@skip_if_server_offline("colony refresh")
def refresh_all_colonies():
    """Periodic task: refresh PI data for all characters with valid tokens."""
    from apps.characters.models import EveCharacter

    characters = EveCharacter.objects.filter(is_active=True, token_expiry__isnull=False, )

    for character in characters:
        try:
            refresh_character_colonies.delay(character.character_id)
        except Exception:
            logger.exception("Failed to queue colony refresh for %s", character.character_name)


@shared_task(name="planetary.refresh_character_colonies")
def refresh_character_colonies(character_id):
    """Refresh PI colony data for a single character."""
    from apps.characters.models import EveCharacter
    from apps.characters.services import get_valid_token
    from apps.planetary.services import sync_colonies

    try:
        character = EveCharacter.objects.get(character_id=character_id)
    except EveCharacter.DoesNotExist:
        return

    token = get_valid_token(character)
    if not token:
        return

    try:
        sync_colonies(character, token)
        logger.info("Colony data refreshed for %s", character.character_name)
    except Exception:
        logger.exception("Colony refresh failed for %s", character.character_name)
