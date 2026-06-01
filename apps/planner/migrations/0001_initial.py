import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("universe", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="SkillPlan",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(default="My Skill Plan", max_length=255)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("owner", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="skill_plans", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-updated_at"],
            },
        ),
        migrations.CreateModel(
            name="SkillPlanEntry",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("target_level", models.IntegerField(default=5)),
                ("is_prerequisite", models.BooleanField(default=False, help_text="Auto-added as a prerequisite")),
                ("plan", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="entries", to="planner.skillplan")),
                ("skill_type", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="universe.evetype")),
            ],
            options={
                "ordering": ["skill_type__name"],
                "unique_together": {("plan", "skill_type")},
            },
        ),
    ]
