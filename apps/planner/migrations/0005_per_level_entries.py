"""Expand skill plan entries to per-level (one entry per skill level)."""

from django.db import migrations


def expand_entries(apps, schema_editor):
    """Expand existing single-level entries into per-level entries.

    e.g. Navigation V -> Navigation I, II, III, IV, V
    """
    SkillPlanEntry = apps.get_model("planner", "SkillPlanEntry")

    for entry in SkillPlanEntry.objects.all().order_by("plan_id", "sort_order"):
        if entry.target_level <= 1:
            continue

        base_order = entry.sort_order
        original_level = entry.target_level

        # Create entries for levels 1 through (target_level - 1)
        for level in range(1, original_level):
            SkillPlanEntry.objects.get_or_create(
                plan_id=entry.plan_id,
                skill_type_id=entry.skill_type_id,
                target_level=level,
                defaults={
                    "is_prerequisite": entry.is_prerequisite,
                    "sort_order": base_order - (original_level - level),
                },
            )


class Migration(migrations.Migration):

    dependencies = [
        ("planner", "0004_add_indexes"),
    ]

    operations = [
        # First change the unique constraint so per-level entries are allowed
        migrations.AlterUniqueTogether(
            name="skillplanentry",
            unique_together={("plan", "skill_type", "target_level")},
        ),
        # Then expand existing entries
        migrations.RunPython(expand_entries, migrations.RunPython.noop),
    ]
