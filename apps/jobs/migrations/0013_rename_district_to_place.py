# Written by hand (#41, job-places.md R5, D9): makemigrations would ask whether the field
# was renamed; RenameField keeps every job's value, removing and adding would lose it.

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("jobs", "0012_remove_job_coordinates"),
    ]

    operations = [
        migrations.RenameField(
            model_name="job",
            old_name="district",
            new_name="place",
        ),
    ]
