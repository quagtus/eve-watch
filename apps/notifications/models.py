from django.db import models

EVENT_TYPE_CHOICES = [("extractor_expired", "Extractor Expired"),
    ("extractor_expiring", "Extractor Expiring Soon"),
    ("contract_finished", "Contract Finished"),
    ("contract_expired", "Contract Expired"),
    ("skill_completed", "Skill Training Completed"),
    ("skill_queue_empty", "Skill Queue Empty"),
    ("no_learning_implants", "No Learning Implants"),
    ("booster_expired", "Booster Expired"), ]

CHANNEL_TYPE_CHOICES = [("ntfy", "ntfy.sh"), ("discord", "Discord Webhook"), ]


class NotificationChannel(models.Model):
    """A delivery channel (ntfy or Discord) for a character."""

    character = models.ForeignKey("characters.EveCharacter", on_delete=models.CASCADE, related_name="notification_channels", )
    channel_type = models.CharField(max_length=20, choices=CHANNEL_TYPE_CHOICES)
    # ntfy fields
    ntfy_server = models.URLField(max_length=500, default="https://ntfy.sh", blank=True, help_text="ntfy server URL", )
    ntfy_topic = models.CharField(max_length=255, blank=True, help_text="ntfy topic name", )
    # Discord fields
    discord_webhook_url = models.URLField(max_length=500, blank=True, help_text="Discord webhook URL", )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("character", "channel_type")

    def __str__(self):
        return f"{self.get_channel_type_display()} for {self.character}"


class NotificationPreference(models.Model):
    """Per-character, per-event notification toggle."""

    character = models.ForeignKey("characters.EveCharacter", on_delete=models.CASCADE, related_name="notification_preferences", )
    event_type = models.CharField(max_length=50, choices=EVENT_TYPE_CHOICES)
    is_enabled = models.BooleanField(default=True)
    advance_minutes = models.IntegerField(default=30, help_text="Minutes before event to send early warning", )

    class Meta:
        unique_together = ("character", "event_type")

    def __str__(self):
        state = "ON" if self.is_enabled else "OFF"
        return f"{self.get_event_type_display()} [{state}] for {self.character}"


class NotificationLog(models.Model):
    """Record of sent notifications for dedup and history."""

    character = models.ForeignKey("characters.EveCharacter", on_delete=models.CASCADE, related_name="notification_logs", )
    event_type = models.CharField(max_length=50, choices=EVENT_TYPE_CHOICES)
    event_key = models.CharField(max_length=255, help_text="Unique key for dedup, e.g. extractor_expired_12345", )
    title = models.CharField(max_length=255)
    message = models.TextField()
    channel_type = models.CharField(max_length=20, choices=CHANNEL_TYPE_CHOICES)
    sent_at = models.DateTimeField(auto_now_add=True)
    success = models.BooleanField(default=True)
    error_message = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-sent_at"]
        indexes = [models.Index(fields=["character", "event_key"]), models.Index(fields=["sent_at"]), ]

    def __str__(self):
        return f"{self.title} ({self.sent_at:%Y-%m-%d %H:%M})"
