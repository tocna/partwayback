from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("generations", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="generation",
            name="color",
            field=models.CharField(default="original", max_length=64),
        ),
    ]