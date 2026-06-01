"""Plan-level CRUD: list, view, create, rename, delete."""
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .. import services
from ..models import SkillPlan


@login_required
def planner(request):
    """Main skill planner page."""
    plan_id = request.GET.get("plan_id")
    if plan_id:
        plan = get_object_or_404(SkillPlan, id=plan_id, owner=request.user)
    else:
        plan = services.get_or_create_plan(request.user)
    plans = SkillPlan.objects.filter(owner=request.user)

    character_id = request.GET.get("character_id")
    bound_characters = plan.character_bindings.select_related("character").all()

    if not character_id:
        first_bound = bound_characters.first()
        if first_bound:
            character_id = str(first_bound.character_id)
        elif hasattr(request, "session"):
            character_id = request.session.get("active_character_id")

    plan_data = services.build_plan_context(plan, character_id, request.user)
    characters = list(request.user.characters.all()) if request.user.is_authenticated else []

    return render(request, "planner/planner.html", {
        "plan": plan, "plans": plans, "characters": characters,
        "bound_characters": bound_characters,
        "selected_character_id": int(character_id) if character_id else None,
        **plan_data,
    })


@login_required
def planner_entries(request, plan_id):
    """HTMX: render plan entries for a specific character."""
    plan = get_object_or_404(SkillPlan, id=plan_id, owner=request.user)
    character_id = request.GET.get("character_id") or request.POST.get("character_id")
    plan_data = services.build_plan_context(plan, character_id, request.user)

    return render(request, "planner/partials/plan_entries.html", {"plan": plan, **plan_data})


@login_required
@require_POST
def planner_rename(request, plan_id):
    """HTMX: rename a plan."""
    plan = get_object_or_404(SkillPlan, id=plan_id, owner=request.user)
    name = request.POST.get("name", "").strip()
    if name:
        plan.name = name[:255]
        plan.save(update_fields=["name", "updated_at"])
    return HttpResponse(f'<span class="text-lg font-medium">{plan.name}</span>')


@login_required
@require_POST
def planner_new(request):
    """Create a new plan and redirect to it."""
    plan = SkillPlan.objects.create(owner=request.user, name="New Skill Plan")
    if request.headers.get("HX-Request"):
        response = HttpResponse(status=200)
        response["HX-Redirect"] = f"/planner/?plan_id={plan.id}"
        return response
    return redirect(f"/planner/?plan_id={plan.id}")


@login_required
@require_POST
def planner_delete(request, plan_id):
    """HTMX: delete a plan."""
    plan = get_object_or_404(SkillPlan, id=plan_id, owner=request.user)
    plan.delete()
    response = HttpResponse(status=200)
    response["HX-Redirect"] = "/planner/"
    return response
