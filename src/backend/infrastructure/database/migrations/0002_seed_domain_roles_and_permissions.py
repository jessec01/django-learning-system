from django.db import migrations

from backend.infrastructure.database.sync_roles import (
    sync_domain_roles_and_permissions,
)


def seed_roles_and_permissions(apps, schema_editor):
    sync_domain_roles_and_permissions(apps_registry=apps)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("database", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            seed_roles_and_permissions,
            reverse_code=noop_reverse,
        ),
    ]
