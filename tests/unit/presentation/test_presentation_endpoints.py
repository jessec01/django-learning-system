import os
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

import django

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SRC_PATH = str(PROJECT_ROOT / "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE", "backend.infrastructure.config.settings"
)
django.setup()

from django.core.management import call_command
from django.db import connections
from django.test.utils import override_settings
from rest_framework.test import APIClient

import backend.presentation.controllers.system_controller  # noqa: F401
from backend.domain.service.roles import Rols
from backend.infrastructure.database.models import (
    PersonModel,
    PersonRoleModel,
    RoleModel,
)
from backend.infrastructure.errors import DatabaseError


class TestPresentationEndpoints(unittest.TestCase):
    """Pruebas de la capa de presentación (DRF APIView, rutas, JWT y códigos HTTP)."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls._tmp_dir = tempfile.TemporaryDirectory()
        cls._sqlite_path = str(Path(cls._tmp_dir.name) / "presentation_test.sqlite3")
        db_map: Any = connections.databases
        cls._orig_db_config = db_map["default"].copy()
        connections.close_all()
        db_map["default"] = {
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
        cls._hosts_override = override_settings(ALLOWED_HOSTS=["*"])
        cls._hosts_override.enable()
        call_command("migrate", verbosity=0)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._hosts_override.disable()
        connections.close_all()
        db_map: Any = connections.databases
        db_map["default"] = cls._orig_db_config
        if "default" in connections.__dict__:
            del connections.__dict__["default"]
        cls._tmp_dir.cleanup()
        super().tearDownClass()

    def setUp(self) -> None:
        PersonRoleModel.objects.all().delete()
        PersonModel.objects.all().delete()
        self.client: Any = APIClient()

    def _register_and_login(
        self,
        username: str,
        email: str,
        role_enum: Rols = Rols.STUDENT,
        password: str = "StrongPass123",
    ) -> dict:
        reg_resp = self.client.post(
            "/api/v1/auth/register",
            {
                "username": username,
                "first_name": "Test",
                "last_name": "User",
                "email": email,
                "phone": "+584241234567",
                "password": password,
            },
            format="json",
        )
        self.assertEqual(reg_resp.status_code, 200, reg_resp.content)

        person_row = PersonModel.objects.get(username=username)
        role_row = RoleModel.objects.get(code=role_enum.name)
        PersonRoleModel.objects.create(person=person_row, role=role_row)

        login_resp = self.client.post(
            "/api/v1/auth/login",
            {"email": email, "password": password},
            format="json",
        )
        self.assertEqual(login_resp.status_code, 200, login_resp.content)
        return login_resp.json()

    def test_home_and_health_endpoints(self) -> None:
        """GET / y GET /api/v1/health devuelven 200 OK; fallo de BD devuelve 503."""
        home_resp = self.client.get("/")
        self.assertEqual(home_resp.status_code, 200)
        self.assertEqual(home_resp.json()["status"], "running")

        health_resp = self.client.get("/api/v1/health")
        self.assertEqual(health_resp.status_code, 200)
        self.assertEqual(health_resp.json()["database"], "connected")

        with patch(
            "backend.presentation.controllers.system_controller.check_database_health",
            side_effect=DatabaseError("db down"),
        ):
            down_resp = self.client.get("/api/v1/health")
            self.assertEqual(down_resp.status_code, 503)
            self.assertEqual(down_resp.json()["code"], "DatabaseError")

    def test_register_and_login_client_errors_return_400(self) -> None:
        """Errores de validación/dominio/aplicación en register y login devuelven 400."""
        bad_reg = self.client.post(
            "/api/v1/auth/register",
            {
                "username": "a",
                "first_name": "T",
                "last_name": "U",
                "email": "bad",
                "phone": "123",
                "password": "123",
            },
            format="json",
        )
        self.assertEqual(bad_reg.status_code, 400)
        self.assertIn("code", bad_reg.json())

        self._register_and_login("jesse_ok", "jesse.ok@example.com")
        bad_login = self.client.post(
            "/api/v1/auth/login",
            {"email": "jesse.ok@example.com", "password": "WrongPassword99"},
            format="json",
        )
        self.assertEqual(bad_login.status_code, 400)

    def test_profile_get_and_patch_with_jwt(self) -> None:
        """GET y PATCH /api/v1/profile requieren Bearer JWT y ejecutan los casos de uso."""
        unauth = self.client.get("/api/v1/profile")
        self.assertEqual(unauth.status_code, 401)

        tokens = self._register_and_login("prof_user", "prof@example.com")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        get_resp = self.client.get("/api/v1/profile")
        self.assertEqual(get_resp.status_code, 200)
        self.assertEqual(get_resp.json()["email"], "prof@example.com")
        self.assertNotIn("password", get_resp.json())

        patch_resp = self.client.patch(
            "/api/v1/profile",
            {"first_name": "NuevoNombre"},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, 200)
        self.assertEqual(patch_resp.json()["first_name"], "NuevoNombre")

    def test_persons_management_endpoints_owner_vs_student(self) -> None:
        """OWNER puede listar, detallar, actualizar y desactivar; STUDENT recibe 400."""
        owner_tokens = self._register_and_login(
            "owner_user", "owner@example.com", role_enum=Rols.OWNER
        )
        student_tokens = self._register_and_login(
            "student_user", "student@example.com", role_enum=Rols.STUDENT
        )

        # Student sin permiso -> 400 (DomainError burbujeado)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {student_tokens['access']}")
        forbidden_list = self.client.get("/api/v1/persons")
        self.assertEqual(forbidden_list.status_code, 400)

        # Owner con permiso -> 200 OK
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {owner_tokens['access']}")
        list_resp = self.client.get("/api/v1/persons")
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(len(list_resp.json()["results"]), 1)

        detail_resp = self.client.get("/api/v1/persons/student_user")
        self.assertEqual(detail_resp.status_code, 200)
        self.assertEqual(detail_resp.json()["email"], "student@example.com")

        update_resp = self.client.patch(
            "/api/v1/persons/student_user",
            {"first_name": "Editado"},
            format="json",
        )
        self.assertEqual(update_resp.status_code, 200)
        self.assertEqual(update_resp.json()["first_name"], "Editado")

        delete_resp = self.client.delete("/api/v1/persons/student_user")
        self.assertEqual(delete_resp.status_code, 200)
        self.assertFalse(PersonModel.objects.get(username="student_user").is_active)

    def test_unexpected_server_exception_returns_503(self) -> None:
        """Cualquier excepción no controlada de servidor devuelve 503 Service Unavailable."""
        with patch(
            "backend.presentation.controllers.system_controller.check_database_health",
            side_effect=RuntimeError("unexpected crash"),
        ):
            resp = self.client.get("/api/v1/health")
            self.assertEqual(resp.status_code, 503)
            self.assertEqual(resp.json()["code"], "InternalServerError")


if __name__ == "__main__":
    unittest.main()
