import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("characters", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="NotificationChannel",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("channel_type", models.CharField(choices=[("ntfy", "ntfy.sh"), ("discord", "Discord Webhook")], max_length=20)),
                ("ntfy_server", models.URLField(blank=True, default="https://ntfy.sh", help_text="ntfy server URL", max_length=500)),
                ("ntfy_topic", models.CharField(blank=True, help_text="ntfy topic name", max_length=255)),
                ("discord_webhook_url", models.URLField(blank=True, help_text="Discord webhook URL", max_length=500)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("character", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="notification_channels", to="characters.evecharacter")),
            ],
            options={
                "unique_together": {("character", "channel_type")},
            },
        ),
        migrations.CreateModel(
            name="NotificationPreference",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("event_type", models.CharField(choices=[("extractor_expired", "Extractor Expired"), ("extractor_expiring", "Extractor Expiring Soon"), ("contract_finished", "Contract Finished"), ("contract_expired", "Contract Expired"), ("skill_completed", "Skill Training Completed"), ("skill_queue_empty", "Skill Queue Empty")], max_length=50)),
                ("is_enabled", models.BooleanField(default=True)),
                ("advance_minutes", models.IntegerField(default=30, help_text="Minutes before event to send early warning")),
                ("character", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="notification_preferences", to="characters.evecharacter")),
            ],
            options={
                "unique_together": {("character", "event_type")},
            },
        ),
        migrations.CreateModel(
            name="NotificationLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("event_type", models.CharField(choices=[("extractor_expired", "Extractor Expired"), ("extractor_expiring", "Extractor Expiring Soon"), ("contract_finished", "Contract Finished"), ("contract_expired", "Contract Expired"), ("skill_completed", "Skill Training Completed"), ("skill_queue_empty", "Skill Queue Empty")], max_length=50)),
                ("event_key", models.CharField(help_text="Unique key for dedup, e.g. extractor_expired_12345", max_length=255)),
                ("title", models.CharField(max_length=255)),
                ("message", models.TextField()),
                ("channel_type", models.CharField(choices=[("ntfy", "ntfy.sh"), ("discord", "Discord Webhook")], max_length=20)),
                ("sent_at", models.DateTimeField(auto_now_add=True)),
                ("success", models.BooleanField(default=True)),
                ("error_message", models.TextField(blank=True, default="")),
                ("character", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="notification_logs", to="characters.evecharacter")),
            ],
            options={
                "ordering": ["-sent_at"],
            },
        ),
        migrations.AddIndex(
            model_name="notificationlog",
            index=models.Index(fields=["character", "event_key"], name="notification_charact_e87a12_idx"),
        ),
        migrations.AddIndex(
            model_name="notificationlog",
            index=models.Index(fields=["sent_at"], name="notification_sent_at_3c1f47_idx"),
        ),
    ]
