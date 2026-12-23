import os
import sys
import tempfile
import unittest
from pathlib import Path

import django
from django.core.management import call_command
from django.db import connections

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SRC_PATH = str(PROJECT_ROOT / "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.infrastructure.config.settings")
django.setup()

from backend.domain.entities.person import Person  # noqa: E402
from backend.domain.service.roles import ResourcePermissions, Rols  # noqa: E402
from backend.infrastructure.database.models import (  # noqa: E402
    PersonModel,
    PersonRoleModel,
    RoleModel,
    RolePermissionModel,
)
from backend.infrastructure.external_services import JWTService  # noqa: E402
from backend.infrastructure.mapper import PersonMapper  # noqa: E402
from backend.infrastructure.server import ServerConfig, load_server_application  # noqa: E402


class TestInfrastructureIntegration(unittest.TestCase):
    """Test de integración normal: conecta server, migraciones, modelos, mapper y JWT."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls._tmp_dir = tempfile.TemporaryDirectory()
        cls._sqlite_path = str(Path(cls._tmp_dir.name) / "infra_integration.sqlite3")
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

    def test_end_to_end_infrastructure_flow(self) -> None:
        """Valida arranque de server, migración, persistencia, mapeo, rol y flujo JWT."""
        # 1. Server listo (WSGI callable + comando Granian)
        server_cfg = ServerConfig.from_env()
        wsgi_app = load_server_application(server_cfg)
        self.assertTrue(callable(wsgi_app))

        # 2. Entidad de dominio -> Mapper -> Persistencia en BD (con id y timestamps)
        domain_person = Person(
            username="owner_integ",
            first_name="Maria",
            last_name="Lopez",
            email="maria@example.com",
            phone="+584120001122",
            password="hashed_password_integ",
        )
        person_model = PersonMapper.to_model(domain_person)
        person_model.save()
        self.assertIsNotNone(person_model.id)
        self.assertIsNotNone(person_model.created_at)
        self.assertIsNotNone(person_model.updated_at)

        # 3. Asignación de rol sembrado desde el dominio y verificación de permisos
        owner_role = RoleModel.objects.get(code=Rols.OWNER.name)
        PersonRoleModel.objects.create(person=person_model, role=owner_role)
        owner_perm_count = RolePermissionModel.objects.filter(
            role=owner_role,
            permission__resource=ResourcePermissions.PERSON.value,
        ).count()
        self.assertEqual(owner_perm_count, 4)

        # 4. Rehidratación desde BD hacia dominio
        persisted = PersonModel.objects.get(pk=person_model.pk)
        rehydrated = PersonMapper.to_domain(persisted)
        self.assertEqual(rehydrated.username, "owner_integ")
        self.assertTrue(rehydrated.is_active)
        self.assertTrue(rehydrated.is_visible)

        # 5. Emisión, verificación y rotación de JWT usando el usuario persistido
        jwt_service = JWTService()
        tokens = jwt_service.generate_tokens(
            subject=persisted.id,
            role=owner_role.name,
            extra_claims={"username": rehydrated.username},
        )
        access_claims = jwt_service.verify_token(tokens["access"], expected_type="access")
        self.assertEqual(access_claims["user_id"], persisted.id)
        self.assertEqual(access_claims["role"], Rols.OWNER.value)
        self.assertEqual(access_claims["username"], "owner_integ")

        refreshed = jwt_service.refresh_access_token(tokens["refresh"])
        refreshed_claims = jwt_service.verify_token(
            refreshed["access"], expected_type="access"
        )
        self.assertEqual(refreshed_claims["user_id"], persisted.id)


if __name__ == "__main__":
    unittest.main()
