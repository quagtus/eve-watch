from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("characters", "0002_add_owner_active_index"),
        ("universe", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="FittingSlotMap",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "slot_type",
                    models.CharField(
                        choices=[
                            ("High Slot", "High Slot"),
                            ("Med Slot", "Med Slot"),
                            ("Low Slot", "Low Slot"),
                            ("Rig Slot", "Rig Slot"),
                            ("Drone Bay", "Drone Bay"),
                            ("Cargo", "Cargo"),
                        ],
                        max_length=20,
                    ),
                ),
                (
                    "group",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="slot_mapping",
                        to="universe.evegroup",
                    ),
                ),
            ],
            options={
                "verbose_name": "Fitting Slot Mapping",
                "verbose_name_plural": "Fitting Slot Mappings",
                "ordering": ["slot_type", "group__name"],
            },
        ),
    ]
