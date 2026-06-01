"""Entry CRUD inside a plan: search, add, remove, clear, bulk delete."""
from django.contrib.auth.decorators import login_required
from django.db.models import Case, Exists, IntegerField, OuterRef, Value, When
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from apps.universe.models import EveSkill, EveType, EveTypeRequiredSkill

from .. import services
from ..models import SkillPlan, SkillPlanEntry


def _render_entries(request, plan):
    """Re-render plan entries partial after a mutation."""
    character_id = request.POST.get("character_id")
    plan_data = services.build_plan_context(plan, character_id, request.user)
    return render(request, "planner/partials/plan_entries.html", {"plan": plan, **plan_data})


@login_required
def planner_search(request, plan_id):
    """HTMX: search skills and items."""
    query = request.GET.get("q", "").strip()
    results = []

    if len(query) >= 2:
        qs = (EveType.objects.filter(name__icontains=query, published=True)
              .select_related("group", "group__category")
              .annotate(
                  relevance=Case(
                      When(name__iexact=query, then=Value(0)),
                      When(name__istartswith=query, then=Value(1)),
                      default=Value(2),
                      output_field=IntegerField(),
                  ),
                  has_skill_details=Exists(EveSkill.objects.filter(eve_type=OuterRef("pk"))),
                  has_required_skills=Exists(EveTypeRequiredSkill.objects.filter(eve_type=OuterRef("pk"))),
              ).order_by("relevance", "name")[:30])
        results = list(qs)

    return render(request, "planner/partials/search_results.html", {
        "results": results, "query": query, "plan_id": plan_id,
    })


@login_required
@require_POST
def planner_add_skill(request, plan_id):
    """HTMX: add a skill (with prerequisites) to the plan."""
    plan = get_object_or_404(SkillPlan, id=plan_id, owner=request.user)
    skill_type_id = request.POST.get("skill_type_id")
    level = int(request.POST.get("level", 5))
    level = max(1, min(5, level))

    if skill_type_id:
        services.add_skill_to_plan(plan, int(skill_type_id), level)
        plan.save(update_fields=["updated_at"])

    return _render_entries(request, plan)


@login_required
@require_POST
def planner_add_item(request, plan_id):
    """HTMX: add all skills required by an item to the plan."""
    plan = get_object_or_404(SkillPlan, id=plan_id, owner=request.user)
    type_id = request.POST.get("type_id")

    if type_id:
        services.add_item_to_plan(plan, int(type_id))
        plan.save(update_fields=["updated_at"])

    return _render_entries(request, plan)


@login_required
@require_POST
def planner_remove_entry(request, plan_id, entry_id):
    """HTMX: remove a single entry from the plan."""
    plan = get_object_or_404(SkillPlan, id=plan_id, owner=request.user)
    SkillPlanEntry.objects.filter(id=entry_id, plan=plan).delete()
    plan.save(update_fields=["updated_at"])

    return _render_entries(request, plan)


@login_required
@require_POST
def planner_clear(request, plan_id):
    """HTMX: clear all entries from the plan."""
    plan = get_object_or_404(SkillPlan, id=plan_id, owner=request.user)
    plan.entries.all().delete()
    plan.save(update_fields=["updated_at"])

    return _render_entries(request, plan)


@login_required
@require_POST
def planner_remove_selected(request, plan_id):
    """HTMX: remove multiple selected entries from the plan."""
    plan = get_object_or_404(SkillPlan, id=plan_id, owner=request.user)
    entry_ids = request.POST.getlist("entry_ids")

    if entry_ids:
        int_ids = []
        for eid in entry_ids:
            try:
                int_ids.append(int(eid))
            except (ValueError, TypeError):
                continue
        SkillPlanEntry.objects.filter(id__in=int_ids, plan=plan).delete()
        plan.save(update_fields=["updated_at"])

    return _render_entries(request, plan)
