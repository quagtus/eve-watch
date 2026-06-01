from django.contrib import admin

from .models import Colony, ExtractorPin


@admin.register(Colony)
class ColonyAdmin(admin.ModelAdmin):
    list_display = ["planet_name", "planet_type", "solar_system_name", "character", "upgrade_level", "num_pins", "last_update", ]
    list_filter = ["planet_type"]
    search_fields = ["planet_name", "solar_system_name", "character__character_name"]
    raw_id_fields = ["character"]


@admin.register(ExtractorPin)
class ExtractorPinAdmin(admin.ModelAdmin):
    list_display = ["product_name", "colony", "expiry_time", "status", "qty_per_cycle", "cycle_time", "head_count", ]
    list_filter = ["colony__planet_type"]
    search_fields = ["product_name", "colony__planet_name"]
    raw_id_fields = ["colony"]
