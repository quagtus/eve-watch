from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("characters", "0003_fittingslotmap"),
    ]

    operations = [
        migrations.DeleteModel(name="FittingSlotMap"),
    ]
