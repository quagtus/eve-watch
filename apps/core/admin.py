from django.contrib import admin

from .models import CharacterGroup, CharacterGroupMembership


class CharacterGroupMembershipInline(admin.TabularInline):
    model = CharacterGroupMembership
    extra = 0
    raw_id_fields = ["character"]


@admin.register(CharacterGroup)
class CharacterGroupAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "sort_order"]
    list_filter = ["owner"]
    search_fields = ["name"]
    inlines = [CharacterGroupMembershipInline]
