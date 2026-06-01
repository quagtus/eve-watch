"""Shared view helpers for character+ESI-token plumbing.

Most authenticated views in this project follow the same pattern: look up the
character by ID (owner-scoped), refresh/validate the ESI token, and either
proceed or bail. Centralising it here avoids drift between apps.
"""
from django.shortcuts import get_object_or_404

from .models import EveCharacter
from .services import get_valid_token


def get_character(request, character_id):
    """Resolve a character owned by the current user, or 404.

    Use this when the view only needs character data (e.g. local DB queries,
    notification settings) and would pay no benefit from refreshing an ESI
    token. If you also need the token, use ``get_character_and_token``.
    """
    return get_object_or_404(
        EveCharacter, character_id=character_id, owner=request.user,
    )


def get_character_and_token(request, character_id):
    """Resolve a character owned by the current user and a valid ESI token.

    Raises Http404 if the character doesn't belong to the current user.
    Returns (character, token) where token may be None when refresh failed or
    no refresh_token is available. Callers decide the degraded path.
    """
    character = get_character(request, character_id)
    token = get_valid_token(character)
    return character, token
