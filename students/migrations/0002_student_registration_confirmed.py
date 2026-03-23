# Generated manually for registration queue workflow

from django.db import migrations, models


def set_existing_students_confirmed(apps, schema_editor):
    Student = apps.get_model('students', 'Student')
    Student.objects.all().update(registration_confirmed=True)


class Migration(migrations.Migration):

    dependencies = [
        ('students', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='student',
            name='registration_confirmed',
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(set_existing_students_confirmed, migrations.RunPython.noop),
    ]
