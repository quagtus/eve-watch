from django.db.models import Case, Count, IntegerField, Q, Value, When
from django.shortcuts import get_object_or_404, render

from .models import (EveCategory, EveGroup, EveMarketGroup, EveSkill, EveType, EveTypeDogmaAttribute, EveTypeRequiredSkill, )


def browser(request):
    """Main browser page with market group tree and skill tree."""
    root_market_groups = (EveMarketGroup.objects.filter(parent_group__isnull=True).annotate(child_count=Count("children")).order_by("name"))

    skill_category = EveCategory.objects.filter(name="Skill").first()
    skill_groups = []
    if skill_category:
        skill_groups = (EveGroup.objects.filter(category=skill_category, published=True).annotate(skill_count=Count("types",
                                                                                                                    filter=Q(types__published=True))).filter(
            skill_count__gt=0).order_by("name"))

    return render(request, "universe/browser.html", {"root_market_groups": root_market_groups, "skill_groups": skill_groups, }, )


def market_group_children(request, market_group_id):
    """HTMX partial: expand a market group to show children or types."""
    group = get_object_or_404(EveMarketGroup, pk=market_group_id)
    children = (group.children.annotate(child_count=Count("children")).order_by("name"))

    types = []
    if group.has_types:
        types = EveType.objects.filter(market_group=group, published=True).order_by("name")

    return render(request, "universe/partials/market_tree_children.html", {"children": children, "types": types, "group": group}, )


def type_list(request, market_group_id):
    """HTMX partial: list types in a market group."""
    group = get_object_or_404(EveMarketGroup, pk=market_group_id)
    types = EveType.objects.filter(market_group=group, published=True).order_by("name")

    return render(request, "universe/partials/type_list.html", {"types": types, "group": group}, )


def type_detail(request, type_id):
    """HTMX partial: show full details for a type."""
    eve_type = get_object_or_404(EveType, pk=type_id)

    # Get published dogma attributes with their definitions
    dogma_attrs = (EveTypeDogmaAttribute.objects.filter(eve_type=eve_type).select_related("attribute",
                                                                                          "attribute__unit").filter(attribute__published=True).order_by(
        "attribute__name"))

    # Get direct skill requirements
    required_skills = (EveTypeRequiredSkill.objects.filter(eve_type=eve_type).select_related("skill_type").order_by("skill_type__name"))

    # Build full prerequisite tree
    skill_tree = _build_skill_tree(eve_type)

    # Check if this is a skill
    skill_details = None
    try:
        skill_details = eve_type.skill_details
    except EveSkill.DoesNotExist:
        pass

    # Market group breadcrumb path
    breadcrumb = _build_market_breadcrumb(eve_type.market_group)

    return render(request,
            "universe/partials/type_detail.html",
            {
                "eve_type": eve_type,
                "dogma_attrs": dogma_attrs,
                "required_skills": required_skills,
                "skill_tree": skill_tree,
                "skill_details": skill_details,
                "breadcrumb": breadcrumb, }, )


def skill_group_types(request, group_id):
    """HTMX partial: list skills in a skill group."""
    group = get_object_or_404(EveGroup, pk=group_id)
    skills = (EveType.objects.filter(group=group, published=True).select_related("skill_details").order_by("name"))

    return render(request, "universe/partials/skill_list.html", {"skills": skills, "group": group}, )


def search_types(request):
    """HTMX partial: search types by name, prioritizing starts-with matches."""
    query = request.GET.get("q", "").strip()
    results = []
    if len(query) >= 2:
        results = (EveType.objects.filter(name__icontains=query, published=True).annotate(relevance=Case(When(name__iexact=query, then=Value(0)),
                When(name__istartswith=query, then=Value(1)),
                default=Value(2),
                output_field=IntegerField(), )).order_by("relevance", "name")[:50])

    return render(request, "universe/partials/search_results.html", {"results": results, "query": query}, )


def _build_skill_tree(eve_type, visited=None):
    """Recursively build the full skill prerequisite tree."""
    if visited is None:
        visited = set()

    tree = []
    requirements = (EveTypeRequiredSkill.objects.filter(eve_type=eve_type).select_related("skill_type").order_by("skill_type__name"))

    for req in requirements:
        node = {"skill": req.skill_type, "level": req.level, "children": [], }
        if req.skill_type.type_id not in visited:
            visited.add(req.skill_type.type_id)
            node["children"] = _build_skill_tree(req.skill_type, visited)
        tree.append(node)

    return tree


def _build_market_breadcrumb(market_group):
    """Build breadcrumb path from market group to root."""
    breadcrumb = []
    current = market_group
    while current:
        breadcrumb.insert(0, current)
        current = current.parent_group
    return breadcrumb
