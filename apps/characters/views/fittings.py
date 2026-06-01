"""Fittings: list, detail (radial layout), EFT import/editor, delete, skill-plan."""
import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render

from apps.core import pricing
from apps.planner.models import SkillPlan, SkillPlanCharacter
from apps.planner.services import add_item_to_plan
from apps.universe.models import EveType

from .. import services
from ..helpers import get_character_and_token
from ..models import EveCharacter

logger = logging.getLogger(__name__)


@login_required
def character_fittings(request, character_id):
    """Fittings list page."""
    character, token = get_character_and_token(request, character_id)

    context = {
        "character": character,
        "token_valid": token is not None,
        "fittings": [],
        "filter_query": request.GET.get("q", ""),
    }

    if not token:
        return render(request, "characters/character_fittings.html", context)

    try:
        raw_fittings = services.get_character_fittings(character_id, token)
        if not raw_fittings:
            raw_fittings = []

        ship_type_ids = {f["ship_type_id"] for f in raw_fittings}
        known_types = {t.type_id: t for t in EveType.objects.filter(type_id__in=ship_type_ids)}

        # Price lookup covers ship hulls + every module/item referenced
        priced_type_ids = set(ship_type_ids)
        for f in raw_fittings:
            for item in f.get("items", []):
                priced_type_ids.add(item["type_id"])
        price_table = pricing.get_prices(priced_type_ids)

        fittings = []
        for f in raw_fittings:
            ship_type = known_types.get(f["ship_type_id"])
            ship_price = pricing.unit_price(price_table, f["ship_type_id"], "sell")
            _, items_price = pricing.enrich_items(
                f.get("items", []), side="sell", price_table=price_table,
            )
            fittings.append({
                "fitting_id": f["fitting_id"],
                "name": f.get("name", "Unnamed"),
                "description": f.get("description", ""),
                "ship_type_id": f["ship_type_id"],
                "ship_name": ship_type.name if ship_type else f"Type #{f['ship_type_id']}",
                "ship_icon_url": ship_type.icon_url if ship_type else "",
                "items_count": len(f.get("items", [])),
                "ship_price": ship_price,
                "items_price": items_price,
                "total_price": ship_price + items_price,
            })

        query = context["filter_query"].lower()
        if query:
            fittings = [f for f in fittings if query in f["name"].lower() or query in f["ship_name"].lower()]

        fittings.sort(key=lambda f: (f["ship_name"], f["name"]))
        context["fittings"] = fittings
    except Exception:
        logger.exception("Fittings fetch failed for %s", character.character_name)

    return render(request, "characters/character_fittings.html", context)


@login_required
def character_fitting_detail(request, character_id, fitting_id):
    """Fitting detail page with radial slot layout and EFT export."""
    character, token = get_character_and_token(request, character_id)

    context = {
        "character": character,
        "token_valid": token is not None,
        "fitting": None,
        "slots": {},
        "radial_slots": [],
        "drone_groups": [],
        "cargo_items": [],
        "eft_text": "",
    }

    if not token:
        return render(request, "characters/character_fitting_detail.html", context)

    try:
        raw_fittings = services.get_character_fittings(character_id, token)
        fitting = next((f for f in raw_fittings if f.get("fitting_id") == fitting_id), None)
    except Exception:
        logger.exception("Fittings fetch failed for %s", character.character_name)
        fitting = None

    if not fitting:
        raise Http404("Fitting not found")

    fitting_info = {
        "fitting_id": fitting["fitting_id"],
        "name": fitting.get("name", "Unnamed"),
        "description": fitting.get("description", ""),
        "ship_type_id": fitting["ship_type_id"],
        "ship_name": "",
    }
    context.update(services.build_fitting_radial_context(
        fitting["ship_type_id"], fitting.get("items", []), fitting_info,
    ))

    return render(request, "characters/character_fitting_detail.html", context)


@login_required
def character_fitting_create_plan(request, character_id, fitting_id):
    """Create a skill plan from a fitting's item prerequisites."""
    if request.method != "POST":
        return redirect("characters:character_fitting_detail", character_id=character_id, fitting_id=fitting_id)

    character, token = get_character_and_token(request, character_id)

    if not token:
        messages.error(request, "ESI token expired.")
        return redirect("characters:character_fitting_detail", character_id=character_id, fitting_id=fitting_id)

    try:
        raw_fittings = services.get_character_fittings(character_id, token)
        fitting = next((f for f in raw_fittings if f.get("fitting_id") == fitting_id), None)
    except Exception:
        logger.exception("Fittings fetch failed for %s", character.character_name)
        fitting = None

    if not fitting:
        raise Http404("Fitting not found")

    ship_type_id = fitting["ship_type_id"]
    ship_type = EveType.objects.filter(type_id=ship_type_id).first()
    ship_name = ship_type.name if ship_type else f"Type #{ship_type_id}"
    fit_name = fitting.get("name", "Unnamed")

    type_ids = {ship_type_id}
    for item in fitting.get("items", []):
        type_ids.add(item["type_id"])

    plan = SkillPlan.objects.create(owner=request.user, name=f"{fit_name} ({ship_name})")
    for tid in type_ids:
        add_item_to_plan(plan, int(tid))
    plan.save(update_fields=["updated_at"])

    SkillPlanCharacter.objects.get_or_create(plan=plan, character=character)

    messages.success(request, f"Skill plan created from fitting '{fit_name}'.")
    return redirect(f"/planner/?plan_id={plan.id}&character_id={character_id}")


@login_required
def character_fitting_delete(request, character_id, fitting_id):
    """Delete a fitting via ESI."""
    if request.method != "POST":
        return redirect("characters:character_fittings", character_id=character_id)

    character, token = get_character_and_token(request, character_id)

    if not token:
        messages.error(request, "ESI token expired.")
        return redirect("characters:character_fittings", character_id=character_id)

    try:
        services.delete_character_fitting(character_id, fitting_id, token)
        messages.success(request, "Fitting deleted.")
    except Exception:
        logger.exception("Fitting delete failed for %s", character.character_name)
        messages.error(request, "Failed to delete fitting.")

    return redirect("characters:character_fittings", character_id=character_id)


@login_required
def character_fitting_import(request, character_id):
    """Fitting editor: paste EFT → preview radial view → save to game."""
    character, token = get_character_and_token(request, character_id)
    template = "characters/character_fitting_import.html"

    user_characters = list(
        EveCharacter.objects.filter(owner=request.user, is_active=True)
        .order_by("character_name"),
    )

    context = {
        "character": character,
        "user_characters": user_characters,
        "selected_target_id": character.character_id,
        "token_valid": token is not None,
        "eft_text": "",
        "error": "",
        "preview": False,
    }

    if not token:
        return render(request, template, context)

    # GET — show textarea, optionally pre-filled from existing fitting
    if request.method == "GET":
        from_id = request.GET.get("from")
        if from_id:
            try:
                all_fittings = services.get_character_fittings(character_id, token)
                source = next((f for f in all_fittings if f.get("fitting_id") == int(from_id)), None)
                if source:
                    info = {"name": source.get("name", "Unnamed"), "ship_name": ""}
                    radial = services.build_fitting_radial_context(
                        source["ship_type_id"], source.get("items", []), info,
                    )
                    context["eft_text"] = radial["eft_text"]
            except Exception:
                logger.exception("Failed to load source fitting for duplicate")
        return render(request, template, context)

    # POST — preview or save
    action = request.POST.get("action", "preview")
    eft_text = request.POST.get("eft_text", "").strip()
    context["eft_text"] = eft_text

    # Resolve target character (defaults to URL character)
    target_id_raw = request.POST.get("target_character_id", "").strip()
    target_character = character
    target_token = token
    if target_id_raw:
        try:
            target_id = int(target_id_raw)
        except ValueError:
            target_id = character.character_id
        if target_id != character.character_id:
            target_character = next(
                (c for c in user_characters if c.character_id == target_id), None,
            )
            if target_character is None:
                context["error"] = "Invalid target character."
                return render(request, template, context)
            target_token = services.get_valid_token(target_character)
    context["selected_target_id"] = target_character.character_id

    fitting_data, error = services.parse_eft_text(eft_text)
    if error:
        context["error"] = error
        return render(request, template, context)

    if fitting_data.get("warning"):
        context["warning"] = fitting_data["warning"]

    if action == "save":
        if not target_token:
            context["error"] = (
                f"ESI token for {target_character.character_name} is not valid. "
                f"Re-authenticate that character first."
            )
        else:
            override_name = request.POST.get("override_name", "").strip()
            save_name = override_name or fitting_data["name"]

            try:
                existing_fittings = services.get_character_fittings(
                    target_character.character_id, target_token,
                )
            except Exception:
                existing_fittings = []

            existing_names = {f.get("name", "") for f in existing_fittings}
            if save_name in existing_names and not override_name:
                # Name conflict — show preview with rename prompt
                version = 2
                while f"{fitting_data['name']}_v{version}" in existing_names:
                    version += 1
                context["conflict"] = True
                context["conflict_name"] = fitting_data["name"]
                context["suggested_name"] = f"{fitting_data['name']}_v{version}"

                fitting_info = {
                    "name": fitting_data["name"],
                    "description": "",
                    "ship_type_id": fitting_data["ship_type_id"],
                    "ship_name": fitting_data["ship_name"],
                }
                context.update(services.build_fitting_radial_context(
                    fitting_data["ship_type_id"], fitting_data["items"], fitting_info,
                ))
                context["preview"] = True
                context["eft_text"] = eft_text
                return render(request, template, context)

            esi_payload = {
                "name": save_name,
                "description": fitting_data["description"],
                "ship_type_id": fitting_data["ship_type_id"],
                "items": fitting_data["items"],
            }
            try:
                services.create_character_fitting(
                    target_character.character_id, target_token, esi_payload,
                )
                messages.success(
                    request,
                    f"Fitting '{save_name}' saved to {target_character.character_name}.",
                )
                return redirect(
                    "characters:character_fittings",
                    character_id=target_character.character_id,
                )
            except Exception as e:
                logger.exception("Fitting save failed for %s", target_character.character_name)
                context["error"] = f"ESI rejected the fitting: {e}"
                # Fall through to show preview with error

    fitting_info = {
        "name": fitting_data["name"],
        "description": "",
        "ship_type_id": fitting_data["ship_type_id"],
        "ship_name": fitting_data["ship_name"],
    }
    context.update(services.build_fitting_radial_context(
        fitting_data["ship_type_id"], fitting_data["items"], fitting_info,
    ))
    context["preview"] = True
    context["eft_text"] = eft_text
    return render(request, template, context)
