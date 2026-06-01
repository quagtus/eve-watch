"""Skill plan business logic: prerequisite resolution, ordering, and context build.

Pure functions and DB queries only — no HTTP/view concerns. Views in
`views/` import from here.
"""
import logging

from apps.characters import services as char_services
from apps.characters.models import EveCharacter
from apps.universe.models import EveTypeRequiredSkill

from .models import SkillPlan, SkillPlanEntry

logger = logging.getLogger(__name__)

ROMAN_TO_INT = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}


def get_or_create_plan(user):
    """Get the user's first plan or create a default one."""
    plan = SkillPlan.objects.filter(owner=user).first()
    if not plan:
        plan = SkillPlan.objects.create(owner=user, name="My Skill Plan")
    return plan


def resolve_skill_requirements(skill_type_id, target_level, result=None):
    """Recursively resolve all skill prerequisites.

    Returns dict: {skill_type_id: max_level_needed}
    """
    if result is None:
        result = {}

    if result.get(skill_type_id, 0) >= target_level:
        return result

    result[skill_type_id] = target_level

    prereqs = EveTypeRequiredSkill.objects.filter(eve_type_id=skill_type_id)
    for prereq in prereqs:
        resolve_skill_requirements(prereq.skill_type_id, prereq.level, result)

    return result


def topological_order(requirements):
    """Return skill_type_ids in prerequisite-first order.

    Given a dict {skill_type_id: level}, returns a list where every
    prerequisite appears before the skills that depend on it.
    """
    skill_ids = set(requirements.keys())
    deps = {sid: set() for sid in skill_ids}
    for sid, prereq_id in EveTypeRequiredSkill.objects.filter(
        eve_type_id__in=skill_ids,
    ).values_list("eve_type_id", "skill_type_id"):
        if prereq_id in skill_ids:
            deps[sid].add(prereq_id)

    ordered = []
    visited = set()

    def visit(sid):
        if sid in visited:
            return
        visited.add(sid)
        for dep in deps.get(sid, set()):
            visit(dep)
        ordered.append(sid)

    for sid in sorted(skill_ids):
        visit(sid)
    return ordered


def next_sort_order(plan):
    """Get the next sort_order value for new entries in a plan."""
    last = plan.entries.order_by("-sort_order").values_list("sort_order", flat=True).first()
    return (last or 0) + 10


def add_skill_to_plan(plan, skill_type_id, target_level):
    """Add a skill and all its prerequisites to a plan in correct order.

    Each level is a separate entry (e.g. Navigation V adds levels I-V).
    """
    requirements = resolve_skill_requirements(skill_type_id, target_level)
    ordered = topological_order(requirements)

    base_order = next_sort_order(plan)
    order_idx = 0
    for sid in ordered:
        max_level = requirements[sid]
        is_prereq = sid != skill_type_id
        for level in range(1, max_level + 1):
            entry, created = SkillPlanEntry.objects.get_or_create(
                plan=plan, skill_type_id=sid, target_level=level,
                defaults={"is_prerequisite": is_prereq, "sort_order": base_order + order_idx * 10})
            if not created and not is_prereq and entry.is_prerequisite:
                entry.is_prerequisite = False
                entry.save()
            order_idx += 1


def add_item_to_plan(plan, type_id):
    """Add all skills required by an item (and their prereqs) to a plan."""
    requirements = {}
    item_reqs = EveTypeRequiredSkill.objects.filter(eve_type_id=type_id)
    for req in item_reqs:
        resolve_skill_requirements(req.skill_type_id, req.level, requirements)

    ordered = topological_order(requirements)
    base_order = next_sort_order(plan)
    order_idx = 0
    for sid in ordered:
        max_level = requirements[sid]
        for level in range(1, max_level + 1):
            entry, created = SkillPlanEntry.objects.get_or_create(
                plan=plan, skill_type_id=sid, target_level=level,
                defaults={"is_prerequisite": False, "sort_order": base_order + order_idx * 10})
            if not created and entry.is_prerequisite:
                entry.is_prerequisite = False
                entry.save()
            order_idx += 1


def build_entry_dep_map(entries, char_skills=None):
    """Build a map of entry_id -> set of prerequisite entry_ids.

    Handles both same-skill level ordering (II after I) and
    cross-skill prerequisites (skill A level 1 after prereq skill B at required level).
    """
    if char_skills is None:
        char_skills = {}

    entry_by_skill_level = {}
    for e in entries:
        entry_by_skill_level[(e.skill_type_id, e.target_level)] = e.id

    # Single bulk fetch for all level-1 entries' cross-skill prereqs
    level_1_skill_ids = {e.skill_type_id for e in entries if e.target_level == 1}
    prereqs_by_skill = {}
    if level_1_skill_ids:
        for sid, pid, plvl in EveTypeRequiredSkill.objects.filter(
            eve_type_id__in=level_1_skill_ids,
        ).values_list("eve_type_id", "skill_type_id", "level"):
            prereqs_by_skill.setdefault(sid, []).append((pid, plvl))

    dep_map = {}
    for e in entries:
        prereq_eids = set()

        if e.target_level > 1:
            prev_key = (e.skill_type_id, e.target_level - 1)
            if prev_key in entry_by_skill_level:
                trained_level = char_skills.get(e.skill_type_id, 0)
                if trained_level < e.target_level - 1:
                    prereq_eids.add(entry_by_skill_level[prev_key])

        if e.target_level == 1:
            for pid, plvl in prereqs_by_skill.get(e.skill_type_id, []):
                prereq_key = (pid, plvl)
                if prereq_key in entry_by_skill_level:
                    trained_level = char_skills.get(pid, 0)
                    if trained_level < plvl:
                        prereq_eids.add(entry_by_skill_level[prereq_key])

        dep_map[e.id] = prereq_eids

    return dep_map


def validate_order(ordered_ids, dep_map):
    """Check that every prerequisite appears before its dependent skill.

    Returns True if valid, or list of (skill_id, missing_prereq_id) violations.
    """
    seen = set()
    violations = []
    for sid in ordered_ids:
        for prereq_id in dep_map.get(sid, set()):
            if prereq_id not in seen:
                violations.append((sid, prereq_id))
        seen.add(sid)
    return True if not violations else violations


def fix_prerequisite_order(entry_ids, dep_map):
    """Given a list of entry IDs, reorder so all prerequisites come before dependents.

    dep_map is {entry_id: {prereq_entry_ids}}.
    Moves prerequisites just before the first entry that needs them,
    preserving the user's intended order as much as possible.
    """
    ordered = list(entry_ids)

    changed = True
    max_passes = 20
    while changed and max_passes > 0:
        changed = False
        max_passes -= 1
        pos = {eid: i for i, eid in enumerate(ordered)}

        for i, eid in enumerate(list(ordered)):
            for prereq_eid in dep_map.get(eid, set()):
                prereq_pos = pos.get(prereq_eid, -1)
                if prereq_pos > i:
                    ordered.remove(prereq_eid)
                    new_i = ordered.index(eid)
                    ordered.insert(new_i, prereq_eid)
                    changed = True
                    break
            if changed:
                break

    return ordered


def sp_per_injector(total_sp):
    """Return SP gained from one skill injector based on character's total SP."""
    if total_sp < 5_000_000:
        return 500_000
    elif total_sp < 50_000_000:
        return 400_000
    elif total_sp < 80_000_000:
        return 300_000
    else:
        return 150_000


def get_character_trained_skills(character_id, user):
    """Fetch a character's trained skills as {skill_type_id: level}."""
    if not character_id:
        return {}
    try:
        character = EveCharacter.objects.get(character_id=character_id, owner=user)
        token = char_services.get_valid_token(character)
        if not token:
            return {}
        skills_data = char_services.get_character_skills(character_id, token)
        return {s["skill_id"]: s.get("active_skill_level", 0) for s in skills_data.get("skills", [])}
    except Exception:
        return {}


def parse_skill_line(line):
    """Parse a skill line like 'Navigation V' or 'Navigation 5'.

    Returns (skill_name, level) or (line, 5) if no level found.
    """
    line = line.strip()
    if not line:
        return None, None

    parts = line.rsplit(None, 1)
    if len(parts) == 2:
        name, maybe_level = parts
        if maybe_level.upper() in ROMAN_TO_INT:
            return name.strip(), ROMAN_TO_INT[maybe_level.upper()]
        if maybe_level in ("1", "2", "3", "4", "5"):
            return name.strip(), int(maybe_level)

    return line, 5


def build_plan_context(plan, character_id=None, user=None):
    """Build plan entries with training times for a character."""
    entries = (plan.entries.select_related("skill_type", "skill_type__skill_details", "skill_type__group").all())

    char_skills = {}
    char_attrs = {"intelligence": 20, "memory": 20, "perception": 20, "willpower": 20, "charisma": 20}
    character = None
    char_total_sp = 0

    if character_id and user:
        try:
            character = EveCharacter.objects.get(character_id=character_id, owner=user)
            token = char_services.get_valid_token(character)
            if token:
                try:
                    attrs_data = char_services.get_character_attributes(character_id, token)
                    for attr_name in char_attrs:
                        if attr_name in attrs_data:
                            char_attrs[attr_name] = attrs_data[attr_name]
                except Exception:
                    logger.exception("Attr fetch failed for %s", character_id)

                try:
                    skills_data = char_services.get_character_skills(character_id, token)
                    char_total_sp = skills_data.get("total_sp", 0)
                    for s in skills_data.get("skills", []):
                        char_skills[s["skill_id"]] = {"level": s.get("active_skill_level", 0), "sp": s.get("skillpoints_in_skill", 0)}
                except Exception:
                    logger.exception("Skills fetch failed for %s", character_id)
        except EveCharacter.DoesNotExist:
            pass

    plan_entries = []
    total_time = 0
    total_sp = 0
    trained_count = 0

    for entry in entries:
        skill = entry.skill_type
        sd = getattr(skill, "skill_details", None)
        rank = sd.training_time_multiplier if sd else 1
        primary_attr = sd.primary_attribute if sd else "intelligence"
        secondary_attr = sd.secondary_attribute if sd else "memory"

        char_data = char_skills.get(skill.type_id, {"level": 0, "sp": 0})
        current_level = char_data["level"]
        current_sp = char_data["sp"]
        is_trained = current_level >= entry.target_level

        target_sp = char_services.sp_for_level(rank, entry.target_level)
        previous_level_sp = char_services.sp_for_level(rank, entry.target_level - 1)
        level_sp = target_sp - previous_level_sp
        sp_needed = 0
        time_seconds = 0
        completion_pct = 0

        primary_val = char_attrs.get(primary_attr, 20)
        secondary_val = char_attrs.get(secondary_attr, 20)
        sp_per_hour = int((primary_val + secondary_val / 2) * 60)

        if not is_trained:
            if current_level == entry.target_level - 1:
                sp_needed = max(0, target_sp - current_sp)
            else:
                sp_needed = level_sp
            time_seconds = char_services.training_time_seconds(sp_needed, primary_val, secondary_val)
            total_time += time_seconds
            total_sp += sp_needed
            if level_sp > 0 and character is not None:
                if current_level == entry.target_level - 1:
                    done = current_sp - previous_level_sp
                    completion_pct = min(99, int((done / level_sp) * 100)) if done > 0 else 0
                else:
                    completion_pct = 0
        else:
            trained_count += 1
            completion_pct = 100

        pips = []
        for i in range(1, 6):
            if i <= current_level:
                pips.append("trained")
            elif i <= entry.target_level:
                pips.append("planned")
            else:
                pips.append("empty")

        plan_entries.append({
            "entry_id": entry.id,
            "skill": skill,
            "target_level": entry.target_level,
            "is_prerequisite": entry.is_prerequisite,
            "is_trained": is_trained,
            "current_level": current_level,
            "sp_needed": sp_needed,
            "sp_needed_fmt": f"{sp_needed:,}".replace(",", " ") if sp_needed else "0",
            "time_seconds": time_seconds,
            "time_str": char_services.format_duration(time_seconds) if time_seconds > 0 else "",
            "primary_attribute": primary_attr,
            "secondary_attribute": secondary_attr,
            "rank": rank,
            "sp_per_hour": sp_per_hour,
            "sp_per_hour_fmt": f"{sp_per_hour:,}".replace(",", " "),
            "pips": pips,
            "completion_pct": completion_pct,
        })

    injectors_needed = 0
    sp_inj = 0
    if character is not None and total_sp > 0:
        sp_inj = sp_per_injector(char_total_sp)
        remaining_sp = total_sp
        sim_total_sp = char_total_sp
        while remaining_sp > 0:
            sp_gain = sp_per_injector(sim_total_sp)
            remaining_sp -= sp_gain
            sim_total_sp += sp_gain
            injectors_needed += 1

    return {
        "entries": plan_entries,
        "total_time_str": char_services.format_duration(total_time) if total_time > 0 else "0m",
        "total_sp": total_sp,
        "total_sp_fmt": f"{total_sp:,}".replace(",", " ") if total_sp else "0",
        "trained_count": trained_count,
        "total_count": len(plan_entries),
        "character": character,
        "has_character": character is not None,
        "char_attrs": char_attrs,
        "char_total_sp": char_total_sp,
        "char_total_sp_fmt": f"{char_total_sp:,}".replace(",", " ") if char_total_sp else "0",
        "injectors_needed": injectors_needed,
        "sp_per_injector": sp_inj,
        "sp_per_injector_fmt": f"{sp_inj:,}".replace(",", " ") if sp_inj else "0",
    }
