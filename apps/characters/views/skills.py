"""Full character skills page with training time calculation and filters."""
import logging

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from apps.universe.models import EveGroup, EveSkill

from .. import services
from ..helpers import get_character_and_token

logger = logging.getLogger(__name__)


@login_required
def character_skills(request, character_id):
    """Full skills page with training time calculation and filters."""
    character, token = get_character_and_token(request, character_id)

    context = {
        "character": character,
        "token_valid": token is not None,
        "groups": [],
        "total_sp": 0,
        "skills_count": 0,
        "filter_group": request.GET.get("group", ""),
        "filter_query": request.GET.get("q", ""),
        "sort_by": request.GET.get("sort", "name"), }

    if not token:
        return render(request, "characters/character_skills.html", context)

    # Fetch character attributes for training time calculation
    char_attrs = {"intelligence": 20, "memory": 20, "perception": 20, "willpower": 20, "charisma": 20}
    try:
        attrs_data = services.get_character_attributes(character_id, token)
        for attr_name in char_attrs:
            if attr_name in attrs_data:
                char_attrs[attr_name] = attrs_data[attr_name]
    except Exception:
        logger.exception("Attributes fetch failed for %s", character.character_name)

    # Fetch character skills from ESI
    try:
        skills_data = services.get_character_skills(character_id, token)
    except Exception:
        logger.exception("Skills fetch failed for %s", character.character_name)
        return render(request, "characters/character_skills.html", context)

    context["total_sp"] = skills_data.get("total_sp", 0)

    char_skill_map = {}
    for s in skills_data.get("skills", []):
        char_skill_map[s["skill_id"]] = {
            "active_skill_level": s.get("active_skill_level", 0),
            "trained_skill_level": s.get("trained_skill_level", 0),
            "skillpoints_in_skill": s.get("skillpoints_in_skill", 0), }

    context["skills_count"] = len(char_skill_map)

    # Get all skill definitions from our DB
    all_skills = (EveSkill.objects.select_related("eve_type", "eve_type__group").filter(eve_type__published=True))

    groups_map = {}
    filter_query = context["filter_query"].lower()
    filter_group = context["filter_group"]

    for skill in all_skills:
        eve_type = skill.eve_type
        group = eve_type.group
        group_name = group.name

        if filter_group and str(group.group_id) != filter_group:
            continue

        if filter_query and filter_query not in eve_type.name.lower():
            continue

        char_data = char_skill_map.get(eve_type.type_id)
        has_skillbook = char_data is not None
        current_level = char_data.get("active_skill_level", 0) if char_data else 0
        current_sp = char_data.get("skillpoints_in_skill", 0) if char_data else 0
        rank = skill.training_time_multiplier or 1

        next_level = current_level + 1
        next_level_time_str = ""
        next_level_time_seconds = 0

        if next_level <= 5:
            sp_needed_total = services.sp_for_level(rank, next_level)
            sp_remaining = max(0, sp_needed_total - current_sp)

            primary = char_attrs.get(skill.primary_attribute, 20)
            secondary = char_attrs.get(skill.secondary_attribute, 20)
            next_level_time_seconds = services.training_time_seconds(sp_remaining, primary, secondary)
            next_level_time_str = services.format_duration(next_level_time_seconds)

        skill_entry = {
            "type_id": eve_type.type_id,
            "name": eve_type.name,
            "icon_url": eve_type.icon_url,
            "rank": rank,
            "current_level": current_level,
            "current_sp": current_sp,
            "is_trained": current_level > 0,
            "has_skillbook": has_skillbook,
            "next_level": next_level if next_level <= 5 else None,
            "next_level_time": next_level_time_str,
            "next_level_time_seconds": next_level_time_seconds,
            "primary_attribute": skill.primary_attribute,
            "secondary_attribute": skill.secondary_attribute, }

        if group_name not in groups_map:
            groups_map[group_name] = {"group_id": group.group_id, "name": group_name, "skills": [], }
        groups_map[group_name]["skills"].append(skill_entry)

    # Sort skills within groups
    sort_by = context["sort_by"]
    for g in groups_map.values():
        if sort_by == "time":
            g["skills"].sort(key=lambda s: (s["next_level_time_seconds"] if s["next_level"] else 999999999, s["name"]))
        elif sort_by == "level":
            g["skills"].sort(key=lambda s: (-s["current_level"], s["name"]))
        else:
            g["skills"].sort(key=lambda s: s["name"])

    context["groups"] = sorted(groups_map.values(), key=lambda g: g["name"])

    all_groups = (EveGroup.objects.filter(category__name="Skill", published=True).order_by("name").values_list("group_id", "name"))
    context["all_groups"] = list(all_groups)
    context["char_attrs"] = char_attrs

    return render(request, "characters/character_skills.html", context)
