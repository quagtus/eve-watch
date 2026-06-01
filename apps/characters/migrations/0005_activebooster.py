import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("characters", "0004_remove_fittingslotmap"),
        ("universe", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="ActiveBooster",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("started_at", models.DateTimeField(auto_now_add=True)),
                ("expires_at", models.DateTimeField()),
                ("notified", models.BooleanField(default=False)),
                ("booster_type", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="universe.evetype")),
                ("character", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="active_booster", to="characters.evecharacter")),
            ],
        ),
        migrations.AddIndex(
            model_name="activebooster",
            index=models.Index(fields=["expires_at", "notified"], name="characters__expires_617d5c_idx"),
        ),
    ]
