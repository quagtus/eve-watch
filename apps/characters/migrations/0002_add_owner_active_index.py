from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("characters", "0001_initial"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="evecharacter",
            index=models.Index(fields=["owner", "is_active"], name="idx_char_owner_active"),
        ),
    ]
