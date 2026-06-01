"""Character group CRUD: create, rename, delete, assign, unassign, reorder."""
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from ..models import CharacterGroup, CharacterGroupMembership


def _swap_neighbor(items, idx, direction):
    """Swap items[idx] with neighbor in given direction. Returns True if swapped."""
    if direction == "up" and idx > 0:
        items[idx], items[idx - 1] = items[idx - 1], items[idx]
        return True
    if direction == "down" and idx < len(items) - 1:
        items[idx], items[idx + 1] = items[idx + 1], items[idx]
        return True
    return False


def _persist_sort_order(items):
    """Write sequential sort_order values back, only updating changed rows."""
    for i, item in enumerate(items):
        if item.sort_order != i:
            item.sort_order = i
            item.save(update_fields=["sort_order"])


@login_required
@require_POST
def create_group(request):
    """Create a new character group."""
    name = request.POST.get("name", "").strip()
    if not name:
        name = "New Group"
    max_order = CharacterGroup.objects.filter(owner=request.user).count()
    CharacterGroup.objects.create(owner=request.user, name=name, sort_order=max_order)
    return redirect("/")


@login_required
@require_POST
def rename_group(request, group_id):
    """HTMX: rename a group, returning the same span the dashboard renders."""
    group = get_object_or_404(CharacterGroup, id=group_id, owner=request.user)
    name = request.POST.get("name", "").strip()
    if name:
        group.name = name[:100]
        group.save(update_fields=["name"])
    return HttpResponse(
        f'<span class="text-sm font-semibold tracking-tight" '
        f'id="group-name-{group.id}">{group.name}</span>',
    )


@login_required
@require_POST
def delete_group(request, group_id):
    """Delete a group (characters become ungrouped)."""
    group = get_object_or_404(CharacterGroup, id=group_id, owner=request.user)
    group.delete()
    return redirect("/")


@login_required
@require_POST
def assign_character(request, group_id):
    """HTMX: assign a character to a group."""
    group = get_object_or_404(CharacterGroup, id=group_id, owner=request.user)
    char_id = request.POST.get("character_id")
    if char_id:
        character = get_object_or_404(request.user.characters, character_id=int(char_id))
        CharacterGroupMembership.objects.filter(character=character, group__owner=request.user).delete()
        max_order = group.memberships.count()
        CharacterGroupMembership.objects.create(group=group, character=character, sort_order=max_order)
    return redirect("/")


@login_required
@require_POST
def unassign_character(request, group_id):
    """HTMX: remove a character from a group."""
    group = get_object_or_404(CharacterGroup, id=group_id, owner=request.user)
    char_id = request.POST.get("character_id")
    if char_id:
        CharacterGroupMembership.objects.filter(group=group, character_id=int(char_id)).delete()
    return redirect("/")


@login_required
@require_POST
def reorder_group(request, group_id):
    """HTMX: move a group up or down."""
    group = get_object_or_404(CharacterGroup, id=group_id, owner=request.user)
    direction = request.POST.get("direction", "")
    groups = list(CharacterGroup.objects.filter(owner=request.user))
    idx = next((i for i, g in enumerate(groups) if g.id == group.id), None)
    if idx is None:
        return redirect("/")

    if _swap_neighbor(groups, idx, direction):
        _persist_sort_order(groups)

    return redirect("/")


@login_required
@require_POST
def reorder_character(request, group_id):
    """HTMX: move a character up or down within a group."""
    group = get_object_or_404(CharacterGroup, id=group_id, owner=request.user)
    char_id = request.POST.get("character_id")
    direction = request.POST.get("direction", "")
    if not char_id:
        return redirect("/")

    memberships = list(group.memberships.all())
    idx = next((i for i, m in enumerate(memberships) if str(m.character_id) == char_id), None)
    if idx is None:
        return redirect("/")

    if _swap_neighbor(memberships, idx, direction):
        _persist_sort_order(memberships)

    return redirect("/")
