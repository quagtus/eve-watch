"""EFT-style skill list import: validate pasted text, then add to plan."""
from django.contrib.auth.decorators import login_required
from django.db.models import Exists, OuterRef
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from apps.universe.models import EveSkill, EveType

from .. import services
from ..models import SkillPlan


@login_required
@require_POST
def planner_import_validate(request, plan_id):
    """HTMX: validate a pasted skill list and return results."""
    get_object_or_404(SkillPlan, id=plan_id, owner=request.user)
    raw_text = request.POST.get("import_text", "")
    lines = [l.strip() for l in raw_text.splitlines() if l.strip()]

    parsed = []
    for line in lines:
        name, level = services.parse_skill_line(line)
        if name:
            parsed.append({"raw": line, "name": name, "level": level})

    if not parsed:
        return render(request, "planner/partials/import_results.html", {
            "items": [], "all_valid": False, "plan_id": plan_id, "empty": True,
        })

    name_list = [p["name"] for p in parsed]
    matching_skills = (
        EveType.objects.filter(name__in=name_list, published=True)
        .filter(Exists(EveSkill.objects.filter(eve_type=OuterRef("pk"))))
        .values_list("name", "type_id"))
    skill_map = {}
    for sname, tid in matching_skills:
        skill_map[sname.lower()] = (sname, tid)

    not_found_names = [p["name"] for p in parsed if p["name"].lower() not in skill_map]
    for nf_name in not_found_names:
        match = (EveType.objects.filter(name__iexact=nf_name, published=True)
                 .filter(Exists(EveSkill.objects.filter(eve_type=OuterRef("pk"))))
                 .values_list("name", "type_id").first())
        if match:
            skill_map[nf_name.lower()] = match

    items = []
    all_valid = True
    for p in parsed:
        lookup = p["name"].lower()
        if lookup in skill_map:
            actual_name, type_id = skill_map[lookup]
            items.append({"raw": p["raw"], "name": actual_name, "level": p["level"], "type_id": type_id, "valid": True})
        else:
            all_valid = False
            items.append({"raw": p["raw"], "name": p["name"], "level": p["level"], "type_id": None, "valid": False})

    return render(request, "planner/partials/import_results.html", {
        "items": items, "all_valid": all_valid, "plan_id": plan_id, "empty": False,
    })


@login_required
@require_POST
def planner_import_add(request, plan_id):
    """HTMX: add validated imported skills to the plan."""
    plan = get_object_or_404(SkillPlan, id=plan_id, owner=request.user)

    type_ids = request.POST.getlist("type_id")
    levels = request.POST.getlist("level")

    for tid, lvl in zip(type_ids, levels):
        try:
            services.add_skill_to_plan(plan, int(tid), int(lvl))
        except (ValueError, TypeError):
            continue

    plan.save(update_fields=["updated_at"])

    character_id = request.POST.get("character_id")
    plan_data = services.build_plan_context(plan, character_id, request.user)
    return render(request, "planner/partials/plan_entries.html", {"plan": plan, **plan_data})
