from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("planner", "0003_add_sort_order"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="skillplan",
            index=models.Index(fields=["owner", "-updated_at"], name="idx_plan_owner_updated"),
        ),
        migrations.AddIndex(
            model_name="skillplanentry",
            index=models.Index(fields=["plan", "sort_order"], name="idx_entry_plan_sort"),
        ),
    ]
