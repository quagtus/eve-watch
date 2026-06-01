"""Sidebar group/item browser endpoints (HTMX)."""
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Exists, OuterRef, Q
from django.shortcuts import get_object_or_404, render

from apps.universe.models import (
    EveCategory,
    EveGroup,
    EveMarketGroup,
    EveType,
    EveTypeRequiredSkill,
)


@login_required
def planner_skill_groups(request, plan_id):
    """HTMX: list skill groups for the sidebar browser."""
    skill_category = EveCategory.objects.filter(name="Skill").first()
    skill_groups = []
    if skill_category:
        skill_groups = (EveGroup.objects.filter(category=skill_category, published=True)
                        .annotate(skill_count=Count("types", filter=Q(types__published=True)))
                        .filter(skill_count__gt=0).order_by("name"))

    return render(request, "planner/partials/browser_skill_groups.html", {
        "skill_groups": skill_groups, "plan_id": plan_id,
    })


@login_required
def planner_skill_group_items(request, plan_id, group_id):
    """HTMX: list skills in a group for the sidebar browser."""
    group = get_object_or_404(EveGroup, pk=group_id)
    skills = (EveType.objects.filter(group=group, published=True)
              .select_related("skill_details").order_by("name"))

    return render(request, "planner/partials/browser_skill_items.html", {
        "skills": skills, "group": group, "plan_id": plan_id,
    })


@login_required
def planner_market_groups(request, plan_id):
    """HTMX: list root market groups for the sidebar browser."""
    root_groups = (EveMarketGroup.objects.filter(parent_group__isnull=True)
                   .annotate(child_count=Count("children")).order_by("name"))

    return render(request, "planner/partials/browser_market_groups.html", {
        "market_groups": root_groups, "plan_id": plan_id,
    })


@login_required
def planner_market_group_children(request, plan_id, market_group_id):
    """HTMX: expand a market group in the sidebar browser."""
    group = get_object_or_404(EveMarketGroup, pk=market_group_id)
    children = group.children.annotate(child_count=Count("children")).order_by("name")

    types = []
    if group.has_types:
        types = (EveType.objects.filter(market_group=group, published=True)
                 .annotate(has_required_skills=Exists(EveTypeRequiredSkill.objects.filter(eve_type=OuterRef("pk"))))
                 .order_by("name"))

    return render(request, "planner/partials/browser_market_children.html", {
        "children": children, "types": types, "group": group, "plan_id": plan_id,
    })
