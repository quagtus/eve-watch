import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("characters", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Colony",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("planet_id", models.IntegerField()),
                ("planet_name", models.CharField(blank=True, default="", max_length=255)),
                ("planet_type", models.CharField(max_length=50)),
                ("solar_system_id", models.IntegerField()),
                ("solar_system_name", models.CharField(blank=True, default="", max_length=255)),
                ("upgrade_level", models.IntegerField(default=0)),
                ("num_pins", models.IntegerField(default=0)),
                ("last_update", models.DateTimeField(blank=True, null=True)),
                ("character", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="colonies", to="characters.evecharacter")),
            ],
            options={
                "verbose_name_plural": "colonies",
                "ordering": ["solar_system_name", "planet_name"],
                "unique_together": {("character", "planet_id")},
            },
        ),
        migrations.CreateModel(
            name="ExtractorPin",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("pin_id", models.BigIntegerField()),
                ("type_id", models.IntegerField()),
                ("type_name", models.CharField(blank=True, default="", max_length=255)),
                ("product_type_id", models.IntegerField(blank=True, null=True)),
                ("product_name", models.CharField(blank=True, default="", max_length=255)),
                ("expiry_time", models.DateTimeField(blank=True, null=True)),
                ("install_time", models.DateTimeField(blank=True, null=True)),
                ("cycle_time", models.IntegerField(blank=True, help_text="Seconds per cycle", null=True)),
                ("qty_per_cycle", models.IntegerField(blank=True, null=True)),
                ("head_count", models.IntegerField(default=0)),
                ("colony", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="extractors", to="planetary.colony")),
            ],
            options={
                "ordering": ["expiry_time"],
                "unique_together": {("colony", "pin_id")},
            },
        ),
    ]
