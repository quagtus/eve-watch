from django.contrib import admin

from .models import NotificationChannel, NotificationLog, NotificationPreference


@admin.register(NotificationChannel)
class NotificationChannelAdmin(admin.ModelAdmin):
    list_display = ["character", "channel_type", "is_active", "created_at", ]
    list_filter = ["channel_type", "is_active"]
    search_fields = ["character__character_name"]
    raw_id_fields = ["character"]


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = ["character", "event_type", "is_enabled", "advance_minutes", ]
    list_filter = ["event_type", "is_enabled"]
    search_fields = ["character__character_name"]
    raw_id_fields = ["character"]


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ["character", "event_type", "title", "channel_type", "success", "sent_at", ]
    list_filter = ["event_type", "channel_type", "success"]
    search_fields = ["character__character_name", "title", "message"]
    raw_id_fields = ["character"]
    readonly_fields = ["sent_at"]
