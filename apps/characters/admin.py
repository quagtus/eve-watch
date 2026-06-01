from django.contrib import admin

from .models import ActiveBooster, EveCharacter


@admin.register(EveCharacter)
class EveCharacterAdmin(admin.ModelAdmin):
    list_display = ["character_id", "character_name", "owner", "corporation_name", "added_at"]
    list_filter = ["corporation_name"]
    search_fields = ["character_name", "corporation_name"]
    raw_id_fields = ["owner"]


@admin.register(ActiveBooster)
class ActiveBoosterAdmin(admin.ModelAdmin):
    list_display = ["character", "booster_type", "started_at", "expires_at", "notified"]
    list_filter = ["notified"]
    search_fields = ["character__character_name", "booster_type__name"]
    raw_id_fields = ["character", "booster_type"]
