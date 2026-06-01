from django.contrib import admin

from .models import SkillPlan, SkillPlanCharacter, SkillPlanEntry


class SkillPlanEntryInline(admin.TabularInline):
    model = SkillPlanEntry
    extra = 0
    raw_id_fields = ["skill_type"]


class SkillPlanCharacterInline(admin.TabularInline):
    model = SkillPlanCharacter
    extra = 0
    raw_id_fields = ["character"]


@admin.register(SkillPlan)
class SkillPlanAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "created_at", "updated_at"]
    search_fields = ["name", "owner__username"]
    inlines = [SkillPlanCharacterInline, SkillPlanEntryInline]
