import os
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

import django
from django.core.management import call_command
from django.db import connections

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SRC_PATH = str(PROJECT_ROOT / "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE", "backend.infrastructure.config.settings"
)
django.setup()

from backend.domain.entities.person import Person
from backend.domain.repositories import IPersonRepository
from backend.infrastructure.database.models import PersonModel
from backend.infrastructure.errors import RepositoryImplError
from backend.infrastructure.repositories_impl.person_repository import (
    PostgresPersonRepository,
)


class TestPostgresPersonRepository(unittest.TestCase):
    """Pruebas unitarias para PostgresPersonRepository (implementación de IPersonRepository)."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls._tmp_dir = tempfile.TemporaryDirectory()
        cls._sqlite_path = str(Path(cls._tmp_dir.name) / "repo_test.sqlite3")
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
        call_command("migrate", verbosity=0)

    @classmethod
    def tearDownClass(cls) -> None:
        connections.close_all()
        db_map: Any = connections.databases
        db_map["default"] = cls._orig_db_config
        if "default" in connections.__dict__:
            del connections.__dict__["default"]
        cls._tmp_dir.cleanup()
        super().tearDownClass()

    def test_implements_iperson_repository_protocol(self) -> None:
        self.assertTrue(issubclass(PostgresPersonRepository, IPersonRepository))

    def test_create_update_and_soft_delete_person(self) -> None:
        repo = PostgresPersonRepository()
        person = Person(
            username="repo_user",
            first_name="Carlos",
            last_name="Mendez",
            email="carlos.mendez@example.com",
            phone="+584121234567",
            password="hashed_password_repo",
        )

        created = repo.create_person(person)
        self.assertEqual(created.username, "repo_user")
        self.assertTrue(PersonModel.objects.filter(username="repo_user").exists())

        person.validate_update_person(first_name="Carlos Eduardo")
        updated = repo.update_person(person)
        self.assertEqual(updated.first_name, "Carlos Eduardo")
        self.assertEqual(
            PersonModel.objects.get(username="repo_user").first_name,
            "Carlos Eduardo",
        )

        deleted = repo.delete_person(person)
        self.assertFalse(deleted.is_active)
        self.assertFalse(deleted.is_visible)
        db_row = PersonModel.objects.get(username="repo_user")
        self.assertFalse(db_row.is_active)
        self.assertFalse(db_row.is_visible)

    def test_duplicate_or_missing_person_raises_repository_impl_error(self) -> None:
        repo = PostgresPersonRepository()
        missing = Person(
            username="missing_user",
            first_name="No",
            last_name="Existe",
            email="missing@example.com",
            phone="+584120000000",
            password="hashed_password",
        )
        with self.assertRaises(RepositoryImplError):
            repo.update_person(missing)

        with self.assertRaises(RepositoryImplError):
            repo.delete_person(missing)

        repo.create_person(missing)
        with self.assertRaises(RepositoryImplError):
            repo.create_person(missing)


if __name__ == "__main__":
    unittest.main()
