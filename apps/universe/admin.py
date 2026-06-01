from django.contrib import admin

from .models import (EveCategory, EveDogmaAttribute, EveDogmaEffect, EveGroup, EveMarketGroup, EveMetaGroup, EveSkill, EveType, EveTypeRequiredSkill, EveUnit, )


@admin.register(EveCategory)
class EveCategoryAdmin(admin.ModelAdmin):
    list_display = ("category_id", "name", "published")
    list_filter = ("published",)
    search_fields = ("name",)


@admin.register(EveGroup)
class EveGroupAdmin(admin.ModelAdmin):
    list_display = ("group_id", "name", "category", "published")
    list_filter = ("published", "category")
    search_fields = ("name",)


@admin.register(EveMarketGroup)
class EveMarketGroupAdmin(admin.ModelAdmin):
    list_display = ("market_group_id", "name", "parent_group", "has_types")
    list_filter = ("has_types",)
    search_fields = ("name",)


@admin.register(EveType)
class EveTypeAdmin(admin.ModelAdmin):
    list_display = ("type_id", "name", "group", "category", "published")
    list_filter = ("published", "category")
    search_fields = ("name",)
    raw_id_fields = ("group", "category", "market_group", "meta_group")


@admin.register(EveUnit)
class EveUnitAdmin(admin.ModelAdmin):
    list_display = ("unit_id", "name", "display_name")
    search_fields = ("name",)


@admin.register(EveMetaGroup)
class EveMetaGroupAdmin(admin.ModelAdmin):
    list_display = ("meta_group_id", "name")
    search_fields = ("name",)


@admin.register(EveDogmaAttribute)
class EveDogmaAttributeAdmin(admin.ModelAdmin):
    list_display = ("attribute_id", "name", "display_name", "published")
    list_filter = ("published",)
    search_fields = ("name", "display_name")


@admin.register(EveDogmaEffect)
class EveDogmaEffectAdmin(admin.ModelAdmin):
    list_display = ("effect_id", "effect_name", "published")
    list_filter = ("published",)
    search_fields = ("effect_name",)


@admin.register(EveSkill)
class EveSkillAdmin(admin.ModelAdmin):
    list_display = ("eve_type", "training_time_multiplier", "primary_attribute", "secondary_attribute")
    search_fields = ("eve_type__name",)


@admin.register(EveTypeRequiredSkill)
class EveTypeRequiredSkillAdmin(admin.ModelAdmin):
    list_display = ("eve_type", "skill_type", "level")
    search_fields = ("eve_type__name", "skill_type__name")
    raw_id_fields = ("eve_type", "skill_type")
