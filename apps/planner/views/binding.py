"""Bind/unbind characters to a plan (multi-character training comparison)."""
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from apps.characters.models import EveCharacter

from ..models import SkillPlan, SkillPlanCharacter


def _render_bound(request, plan):
    bound = plan.character_bindings.select_related("character").all()
    all_chars = list(request.user.characters.all())
    return render(request, "planner/partials/bound_characters.html", {
        "plan": plan, "bound_characters": bound, "characters": all_chars,
    })


@login_required
@require_POST
def planner_bind_character(request, plan_id):
    """HTMX: bind a character to a plan."""
    plan = get_object_or_404(SkillPlan, id=plan_id, owner=request.user)
    char_id = request.POST.get("character_id")
    if char_id:
        character = get_object_or_404(EveCharacter, character_id=int(char_id), owner=request.user)
        SkillPlanCharacter.objects.get_or_create(plan=plan, character=character)
    return _render_bound(request, plan)


@login_required
@require_POST
def planner_unbind_character(request, plan_id):
    """HTMX: unbind a character from a plan."""
    plan = get_object_or_404(SkillPlan, id=plan_id, owner=request.user)
    char_id = request.POST.get("character_id")
    if char_id:
        SkillPlanCharacter.objects.filter(plan=plan, character_id=int(char_id)).delete()
    return _render_bound(request, plan)
