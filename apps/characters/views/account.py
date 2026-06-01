"""Character account management: list, switch, remove, detail, refresh, alerts."""
import logging

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.planner.models import SkillPlanCharacter
from apps.universe.models import EveType

from .. import services
from ..helpers import get_character_and_token
from ..models import ActiveBooster, EveCharacter

logger = logging.getLogger(__name__)


@login_required
def character_list(request):
    """HTMX partial: list all characters for current user."""
    characters = request.user.characters.all()
    active_id = request.session.get("active_character_id")
    return render(request, "characters/character_list.html", {"characters": characters, "active_character_id": active_id, })


@login_required
def character_switch(request, character_id):
    """Switch the active character."""
    character = get_object_or_404(EveCharacter, character_id=character_id, owner=request.user)
    request.session["active_character_id"] = character.character_id
    messages.success(request, f"Switched to {character.character_name}")
    return redirect("/")


@login_required
def character_remove(request, character_id):
    """Remove a character from the account."""
    if request.method != "POST":
        return redirect("/")

    character = get_object_or_404(EveCharacter, character_id=character_id, owner=request.user)
    name = character.character_name
    character.delete()

    # If we removed the active character, switch to another
    remaining = request.user.characters.first()
    if remaining:
        request.session["active_character_id"] = remaining.character_id
    else:
        request.session.pop("active_character_id", None)

    # If no characters left, log out
    if not request.user.characters.exists():
        logout(request)
        messages.info(request, f"{name} removed. No characters remaining — logged out.")
        return redirect("/")

    messages.success(request, f"{name} has been removed.")
    return redirect("/")


@login_required
def character_detail(request, character_id):
    """Full character view page."""
    character, token = get_character_and_token(request, character_id)

    context = {
        "character": character,
        "token_valid": token is not None,
        "skills_data": None,
        "skill_queue": [],
        "implants": [],
        "implant_types": [],
        "has_learning_implants": False,
        "has_implant_scope": "esi-clones.read_implants.v1" in (character.scopes or "") if token else False,
        "clone_info": None,
        "wallet_balance": None,
        "wallet_journal": [],
        "contracts": [], }

    if not token:
        return render(request, "characters/character_detail.html", context)

    # Fetch skills
    try:
        skills_data = services.get_character_skills(character_id, token)
        context["skills_data"] = {
            "total_sp": skills_data.get("total_sp", 0),
            "unallocated_sp": skills_data.get("unallocated_sp", 0),
            "skills_count": len(skills_data.get("skills", [])), }
    except Exception:
        logger.exception("Skills fetch failed for %s", character.character_name)

    # Fetch skill queue
    try:
        raw_queue = services.get_character_skillqueue(character_id, token)
        now = timezone.now()
        skill_ids = {e["skill_id"] for e in raw_queue if e.get("skill_id")}
        skill_names = dict(
            EveType.objects.filter(type_id__in=skill_ids).values_list("type_id", "name"),
        )
        queue = []
        for entry in raw_queue:
            finish = entry.get("finish_date")
            if not finish:
                continue
            finish_dt = parse_datetime(finish)
            if not finish_dt or finish_dt <= now:
                continue

            sid = entry["skill_id"]
            skill_name = skill_names.get(sid, f"Skill #{sid}")
            start_dt = parse_datetime(entry.get("start_date", ""))
            time_remaining = services.format_duration(int((finish_dt - now).total_seconds()))
            is_active = start_dt and start_dt <= now
            queue.append({
                "skill_name": skill_name,
                "finished_level": entry.get("finished_level", "?"),
                "finish_date": finish_dt,
                "time_remaining": time_remaining,
                "is_active": is_active, })
        context["skill_queue"] = queue
    except Exception:
        logger.exception("Skill queue fetch failed for %s", character.character_name)

    # Fetch implants (requires esi-clones.read_implants.v1 scope)
    if "esi-clones.read_implants.v1" in (character.scopes or ""):
        try:
            implant_ids = services.get_character_implants(character_id, token)
            implant_types = []
            has_learning = False

            if implant_ids:
                known_types = {t.type_id: t for t in EveType.objects.filter(type_id__in=implant_ids)}
                for tid in implant_ids:
                    eve_type = known_types.get(tid)
                    name = eve_type.name if eve_type else f"Type #{tid}"
                    is_learning = services.is_learning_implant(eve_type)
                    if is_learning:
                        has_learning = True

                    implant_types.append({
                        "type_id": tid,
                        "name": name,
                        "icon_url": eve_type.icon_url if eve_type else "",
                        "is_learning": is_learning, })

            context["implants"] = implant_ids
            context["implant_types"] = implant_types
            context["has_learning_implants"] = has_learning
        except Exception:
            logger.exception("Implants fetch failed for %s", character.character_name)

    # Fetch clone info
    try:
        clone_info = services.get_character_clones(character_id, token)
        home = clone_info.get("home_location", {})
        context["clone_info"] = {
            "home_station_id": home.get("location_id"),
            "home_type": home.get("location_type", ""),
            "jump_clones": clone_info.get("jump_clones", []),
            "last_clone_jump": clone_info.get("last_clone_jump_date"), }
    except Exception:
        logger.exception("Clones fetch failed for %s", character.character_name)

    # Fetch wallet balance + journal
    try:
        balance = services.get_character_wallet_balance(character_id, token)
        context["wallet_balance"] = balance
    except Exception:
        logger.exception("Wallet balance fetch failed for %s", character.character_name)

    try:
        journal = services.get_character_wallet_journal(character_id, token)
        context["wallet_journal"] = journal[:10] if journal else []
    except Exception:
        logger.exception("Wallet journal fetch failed for %s", character.character_name)

    # Fetch contracts
    try:
        contracts = services.get_character_contracts(character_id, token)
        contracts.sort(key=lambda c: c.get("date_issued", ""), reverse=True)
        context["contracts"] = contracts[:10] if contracts else []
    except Exception:
        logger.exception("Contracts fetch failed for %s", character.character_name)

    # Compute bound skill plan completion

    plan_bindings = SkillPlanCharacter.objects.filter(character=character).select_related("plan")
    skill_plans = []
    char_skill_map = {}
    if plan_bindings.exists():
        try:
            skills_data_raw = services.get_character_skills(character_id, token)
            for s in skills_data_raw.get("skills", []):
                char_skill_map[s["skill_id"]] = s.get("active_skill_level", 0)
        except Exception:
            pass

    for binding in plan_bindings:
        plan = binding.plan
        entries = plan.entries.all()
        total = entries.count()
        trained = 0
        for entry in entries:
            current_level = char_skill_map.get(entry.skill_type_id, 0)
            if current_level >= entry.target_level:
                trained += 1
        pct = int((trained / total) * 100) if total > 0 else 0
        # SVG circle dasharray: circumference = 2π × 15.5 ≈ 97.39
        dash = round(97.39 * pct / 100, 1)
        gap = round(97.39 - dash, 1)
        skill_plans.append({"plan": plan, "total": total, "trained": trained, "pct": pct, "dash": dash, "gap": gap})
    context["skill_plans"] = skill_plans

    context["active_booster"] = ActiveBooster.objects.filter(
        character=character,
    ).select_related("booster_type").first()
    context["booster_choices"] = list(
        EveType.objects.filter(published=True)
        .filter(
            Q(category__name__iexact="implant", group__name__icontains="booster")
            | Q(name__icontains="cerebral accelerator"),
        )
        .order_by("name")
        .values("type_id", "name"),
    )

    return render(request, "characters/character_detail.html", context)


@login_required
def character_refresh(request, character_id):
    """Manual refresh: update public info and redirect back to character detail."""
    character = get_object_or_404(EveCharacter, character_id=character_id, owner=request.user)
    try:
        info = services.get_character_public_info(character.character_id)
        for field in ("corporation_id", "corporation_name", "alliance_id", "alliance_name"):
            new_val = info.get(field) or ("" if field.endswith("_name") else None)
            setattr(character, field, new_val)
        character.save(update_fields=["corporation_id", "corporation_name", "alliance_id", "alliance_name"])
        messages.success(request, f"Refreshed data for {character.character_name}")
    except Exception:
        logger.exception("Manual refresh failed for %s", character.character_name)
        messages.error(request, "Refresh failed — ESI may be unavailable")
    return redirect("characters:character_detail", character_id=character_id)


@login_required
def dashboard_alerts(request):
    """HTMX partial: check all characters for implant warnings."""
    html_parts = []

    for character in request.user.characters.all():
        token = services.get_valid_token(character)
        if not token:
            continue

        # Skip if character doesn't have the implants scope
        if "esi-clones.read_implants.v1" not in (character.scopes or ""):
            continue

        try:
            implant_ids = services.get_character_implants(character.character_id, token)
            has_learning = False
            if implant_ids:
                known_types = {t.type_id: t for t in EveType.objects.filter(type_id__in=implant_ids)}
                for tid in implant_ids:
                    eve_type = known_types.get(tid)
                    if services.is_learning_implant(eve_type):
                        has_learning = True
                        break

            if not has_learning:
                html_parts.append(f'<div class="flex items-start gap-2 p-2.5 mb-1.5 rounded-lg bg-eve-warning-dim text-eve-warning text-xs">'
                                  f'<span class="material-icons text-base flex-shrink-0 mt-0.5">warning</span>'
                                  f'<span><strong>{character.character_name}</strong> has no learning implants</span>'
                                  f'</div>')
        except Exception:
            logger.exception("Implant check failed for %s", character.character_name)

    if not html_parts:
        return HttpResponse('<p class="text-xs text-eve-muted">All good</p>')

    return HttpResponse("".join(html_parts))
