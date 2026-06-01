"""Drag-and-drop reorder with prerequisite-violation detection + auto-fix."""
import json

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from .. import services
from ..models import SkillPlan


def _parse_reorder_request(request):
    """Parse entry_ids, character_id, and force flag from JSON or form POST."""
    try:
        body = json.loads(request.body)
        return (body.get("entry_ids", []),
                body.get("character_id"),
                body.get("force", False))
    except (json.JSONDecodeError, AttributeError):
        return (request.POST.getlist("entry_ids"),
                request.POST.get("character_id"),
                request.POST.get("force") == "true")


def _save_order(plan, int_ids, entries_map):
    """Save sort_order values to DB."""
    for i, eid in enumerate(int_ids):
        if eid in entries_map:
            entries_map[eid].sort_order = i * 10
            entries_map[eid].save(update_fields=["sort_order"])
    plan.save(update_fields=["updated_at"])


@login_required
@require_POST
def planner_reorder(request, plan_id):
    """Reorder plan entries. If prereqs violated, returns JSON with violations.
    If force=true, auto-fixes by moving prereqs before the skill.
    Prereqs already trained by the bound character are ignored.
    """
    plan = get_object_or_404(SkillPlan, id=plan_id, owner=request.user)
    entry_ids, character_id, force = _parse_reorder_request(request)

    if not entry_ids:
        return HttpResponse(status=400)

    int_ids = [int(eid) for eid in entry_ids]
    entries_map = {e.id: e for e in plan.entries.select_related("skill_type").filter(id__in=int_ids)}

    char_skills = services.get_character_trained_skills(character_id, request.user)
    dep_map = services.build_entry_dep_map(entries_map.values(), char_skills)

    result = services.validate_order(int_ids, dep_map)

    if result is True:
        _save_order(plan, int_ids, entries_map)
        plan_data = services.build_plan_context(plan, character_id, request.user)
        return render(request, "planner/partials/plan_entries.html", {"plan": plan, **plan_data})

    if force:
        fixed_ids = services.fix_prerequisite_order(int_ids, dep_map)
        _save_order(plan, fixed_ids, entries_map)
        plan_data = services.build_plan_context(plan, character_id, request.user)
        return render(request, "planner/partials/plan_entries.html", {"plan": plan, **plan_data})

    entry_labels = {}
    for e in entries_map.values():
        entry_labels[e.id] = f"{e.skill_type.name} {e.target_level}"
    violations = []
    seen_pairs = set()
    for entry_id, prereq_entry_id in result:
        pair = (entry_id, prereq_entry_id)
        if pair not in seen_pairs:
            seen_pairs.add(pair)
            prereq_entry = entries_map.get(prereq_entry_id)
            prereq_trained = False
            if prereq_entry:
                prereq_trained = char_skills.get(prereq_entry.skill_type_id, 0) >= prereq_entry.target_level
            violations.append({
                "skill": entry_labels.get(entry_id, f"#{entry_id}"),
                "needs": entry_labels.get(prereq_entry_id, f"#{prereq_entry_id}"),
                "trained": prereq_trained,
            })

    return HttpResponse(
        json.dumps({"status": "prereq_violation", "violations": violations}),
        content_type="application/json",
        status=409,
    )
