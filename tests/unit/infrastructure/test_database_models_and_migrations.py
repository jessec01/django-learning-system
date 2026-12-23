import os
import sys
import tempfile
import unittest
from pathlib import Path

import django
from django.core.management import call_command
from django.db import IntegrityError, connections

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SRC_PATH = str(PROJECT_ROOT / "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.infrastructure.config.settings")
django.setup()

from backend.domain.service.roles import (  # noqa: E402
    Actions,
    LevelPrivilege,
    Permissions,
    ResourcePermissions,
    Rols,
)
from backend.infrastructure.database.models import (  # noqa: E402
    PermissionModel,
    PersonModel,
    PersonRoleModel,
    RoleModel,
    RolePermissionModel,
)
from backend.infrastructure.database.sync_roles import (  # noqa: E402
    sync_domain_roles_and_permissions,
)
from backend.infrastructure.errors import DatabaseError  # noqa: E402


class TestDatabaseModelsAndMigrations(unittest.TestCase):
    """Pruebas unitarias de la Tarea 2: modelos ORM, migraciones y acople con dominio."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls._tmp_dir = tempfile.TemporaryDirectory()
        cls._sqlite_path = str(Path(cls._tmp_dir.name) / "test_db.sqlite3")
        cls._orig_db_config = connections.databases["default"].copy()
        connections.close_all()
        connections.databases["default"] = {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": cls._sqlite_path,
            "ATOMIC_REQUESTS": False,
            "AUTOCOMMIT": True,
            "CONN_MAX_AGE": 0,
            "CONN_HEALTH_CHECKS": False,
            "OPTIONS": {},
            "TIME_ZONE": None,
            "USER": "",
            "PASSWORD": "",
            "HOST": "",
            "PORT": "",
            "TEST": {"NAME": None},
        }
        del connections["default"]
        call_command("migrate", verbosity=0)

    @classmethod
    def tearDownClass(cls) -> None:
        connections.close_all()
        connections.databases["default"] = cls._orig_db_config
        if "default" in connections.__dict__:
            del connections.__dict__["default"]
        cls._tmp_dir.cleanup()
        super().tearDownClass()

    def test_migrations_create_and_seed_all_domain_roles_and_permissions(self) -> None:
        """La migración inicial y data migration deben poblar roles y permisos del dominio."""
        self.assertEqual(RoleModel.objects.count(), len(Rols))
        for rol in Rols:
            role_obj = RoleModel.objects.get(code=rol.name)
            self.assertEqual(role_obj.name, rol.value)
            self.assertEqual(role_obj.level, LevelPrivilege[rol.name].value)

        atomic_actions = [a for a in Actions if a != Actions.NONE and a.name]
        self.assertEqual(
            PermissionModel.objects.count(),
            len(ResourcePermissions) * len(atomic_actions),
        )

        # Verificar permisos exactos de OWNER y SUPERADMIN según Permissions del dominio
        owner_role = RoleModel.objects.get(code=Rols.OWNER.name)
        owner_actions = set(
            RolePermissionModel.objects.filter(role=owner_role).values_list(
                "permission__resource", "permission__action"
            )
        )
        self.assertEqual(
            owner_actions,
            {
                (ResourcePermissions.PERSON.value, "CREATE"),
                (ResourcePermissions.PERSON.value, "UPDATE"),
                (ResourcePermissions.PERSON.value, "DELETE"),
                (ResourcePermissions.PERSON.value, "READ"),
            },
        )

        superadmin_role = RoleModel.objects.get(code=Rols.SUPERADMIN.name)
        superadmin_actions = set(
            RolePermissionModel.objects.filter(role=superadmin_role).values_list(
                "permission__resource", "permission__action"
            )
        )
        self.assertEqual(
            superadmin_actions,
            {(ResourcePermissions.PERSON.value, "READ")},
        )

        admin_role = RoleModel.objects.get(code=Rols.ADMIN.name)
        self.assertEqual(RolePermissionModel.objects.filter(role=admin_role).count(), 0)

    def test_sync_domain_roles_and_permissions_is_idempotent(self) -> None:
        """Ejecutar sync_domain_roles_and_permissions varias veces no duplica registros."""
        first = sync_domain_roles_and_permissions()
        second = sync_domain_roles_and_permissions()

        self.assertEqual(first, second)
        self.assertEqual(first["roles"], len(Rols))
        expected_links = sum(
            len(
                [
                    a
                    for a in Actions
                    if a != Actions.NONE and a.name and a in mask
                ]
            )
            for resource_map in Permissions.values()
            for mask in resource_map.values()
        )
        self.assertEqual(first["role_permissions"], expected_links)

    def test_person_model_fields_timestamps_and_person_role_link(self) -> None:
        """PersonModel debe incluir id, created_at, updated_at, unicidad y relación con RoleModel."""
        person = PersonModel.objects.create(
            username="jesse_dev",
            first_name="Jesse",
            last_name="Castillo",
            email="jesse@example.com",
            phone="+584120000000",
            password="hashed_password_123",
        )
        self.assertIsNotNone(person.id)
        self.assertIsNotNone(person.created_at)
        self.assertIsNotNone(person.updated_at)
        self.assertTrue(person.is_active)
        self.assertTrue(person.is_visible)

        owner_role = RoleModel.objects.get(code=Rols.OWNER.name)
        link = PersonRoleModel.objects.create(person=person, role=owner_role)
        self.assertIsNotNone(link.assigned_at)
        self.assertEqual(person.person_roles.count(), 1)

        # Unicidad en person_roles
        with self.assertRaises(IntegrityError):
            PersonRoleModel.objects.create(person=person, role=owner_role)

        # Unicidad en username
        with self.assertRaises(IntegrityError):
            PersonModel.objects.create(
                username="jesse_dev",
                first_name="Otro",
                last_name="User",
                email="otro@example.com",
                phone="+584120000001",
                password="hash",
            )

    def test_no_pending_migrations_detected(self) -> None:
        """makemigrations --check --dry-run no debe detectar cambios pendientes."""
        call_command("makemigrations", "database", check=True, dry_run=True, verbosity=0)

    def test_sync_wraps_unexpected_errors_in_database_error(self) -> None:
        """Si ocurre un fallo inesperado durante sync, debe elevar DatabaseError."""
        class BrokenRegistry:
            def get_model(self, app_label, model_name):
                raise RuntimeError("boom")

        with self.assertRaises(DatabaseError):
            sync_domain_roles_and_permissions(apps_registry=BrokenRegistry())


if __name__ == "__main__":
    unittest.main()
