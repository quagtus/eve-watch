"""Celery tasks for character data refresh."""

import logging

from celery import shared_task

from apps.characters.services import skip_if_server_offline

logger = logging.getLogger(__name__)


@shared_task(name="characters.refresh_all_characters")
@skip_if_server_offline("character refresh")
def refresh_all_characters():
    """Periodic task: refresh public info (corp, alliance) for all active characters."""
    from apps.characters.models import EveCharacter
    from apps.characters.services import get_character_public_info

    characters = EveCharacter.objects.filter(is_active=True)
    updated = 0

    for character in characters:
        try:
            info = get_character_public_info(character.character_id)
            changed = False
            for field in ("corporation_id", "corporation_name", "alliance_id", "alliance_name"):
                new_val = info.get(field) or ("" if field.endswith("_name") else None)
                if getattr(character, field) != new_val:
                    setattr(character, field, new_val)
                    changed = True
            if changed:
                character.save(update_fields=["corporation_id", "corporation_name", "alliance_id", "alliance_name"])
                updated += 1
        except Exception:
            logger.exception("Public info refresh failed for %s", character.character_name)

    logger.info("Refreshed %d/%d characters", updated, characters.count())
