import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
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
from backend.infrastructure.database.models import PersonModel  # noqa: E402
from backend.infrastructure.errors import MapperError, PersonMapperError  # noqa: E402
from backend.infrastructure.mapper import PersonMapper  # noqa: E402


class TestPersonMapper(unittest.TestCase):
    """Pruebas unitarias de la Tarea 3: PersonMapper y PersonMapperError."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls._tmp_dir = tempfile.TemporaryDirectory()
        cls._sqlite_path = str(Path(cls._tmp_dir.name) / "mapper_test.sqlite3")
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

    def _build_domain_person(self, username: str = "ana_dev") -> Person:
        return Person(
            username=username,
            first_name="Ana",
            last_name="Gomez",
            email=f"{username}@example.com",
            phone="+584121112233",
            password="hashed_secret_password",
        )

    def test_to_model_persists_with_id_and_timestamps(self) -> None:
        """to_model convierte Person a PersonModel y al guardar genera id, created_at, updated_at."""
        entity = self._build_domain_person("ana_persist")
        model = PersonMapper.to_model(entity)
        self.assertIsInstance(model, PersonModel)
        model.save()

        self.assertIsNotNone(model.id)
        self.assertIsNotNone(model.created_at)
        self.assertIsNotNone(model.updated_at)
        self.assertEqual(model.username, "ana_persist")
        self.assertTrue(model.is_active)
        self.assertTrue(model.is_visible)

    def test_to_model_updates_existing_instance_preserving_id(self) -> None:
        """to_model con instance existente actualiza atributos sin perder id ni created_at."""
        entity = self._build_domain_person("ana_update")
        model = PersonMapper.to_model(entity)
        model.save()
        original_id = model.id
        original_created_at = model.created_at

        entity.validate_update_person(first_name="Ana Maria", phone="+584140009988")
        entity.hide_profile()
        updated_model = PersonMapper.to_model(entity, instance=model)
        updated_model.save()

        self.assertEqual(updated_model.id, original_id)
        self.assertEqual(updated_model.created_at, original_created_at)
        self.assertEqual(updated_model.first_name, "Ana Maria")
        self.assertEqual(updated_model.phone, "+584140009988")
        self.assertTrue(updated_model.is_active)
        self.assertFalse(updated_model.is_visible)

    def test_to_domain_rehydrates_active_hidden_and_inactive_states(self) -> None:
        """to_domain rehidrata fielmente los estados is_active e is_visible de Person."""
        active_hidden = PersonModel(
            username="hidden_user",
            first_name="Luis",
            last_name="Perez",
            email="luis@example.com",
            phone="+584129998877",
            password="hash",
            is_active=True,
            is_visible=False,
        )
        domain_hidden = PersonMapper.to_domain(active_hidden)
        self.assertTrue(domain_hidden.is_active)
        self.assertFalse(domain_hidden.is_visible)

        inactive = PersonModel(
            username="inactive_user",
            first_name="Carlos",
            last_name="Ruiz",
            email="carlos@example.com",
            phone="+584127776655",
            password="hash",
            is_active=False,
            is_visible=False,
        )
        domain_inactive = PersonMapper.to_domain(inactive)
        self.assertFalse(domain_inactive.is_active)
        self.assertFalse(domain_inactive.is_visible)

    def test_persistence_dict_helpers_include_bd_metadata(self) -> None:
        """to_persistence_dict y from_model_to_dict incluyen id, created_at y updated_at."""
        entity = self._build_domain_person("dict_user")
        now = datetime.now(timezone.utc)
        payload = PersonMapper.to_persistence_dict(
            entity,
            record_id=42,
            created_at=now,
            updated_at=now,
        )
        self.assertEqual(payload["id"], 42)
        self.assertEqual(payload["created_at"], now)
        self.assertEqual(payload["updated_at"], now)
        self.assertEqual(payload["username"], "dict_user")

        model = PersonMapper.to_model(entity)
        model.save()
        model_dict = PersonMapper.from_model_to_dict(model)
        self.assertEqual(model_dict["id"], model.id)
        self.assertEqual(model_dict["created_at"], model.created_at)
        self.assertEqual(model_dict["updated_at"], model.updated_at)

    def test_invalid_inputs_raise_person_mapper_error(self) -> None:
        """Entradas inválidas o estados inconsistentes deben lanzar PersonMapperError (MapperError)."""
        with self.assertRaises(PersonMapperError):
            PersonMapper.to_model("not_a_person")  # type: ignore[arg-type]

        with self.assertRaises(MapperError):
            PersonMapper.to_model(self._build_domain_person(), instance="bad")  # type: ignore[arg-type]

        with self.assertRaises(PersonMapperError):
            PersonMapper.to_domain({"username": "dict"})  # type: ignore[arg-type]

        inconsistent = PersonModel(
            username="bad_state",
            first_name="Bad",
            last_name="State",
            email="bad@example.com",
            phone="+584120000000",
            password="hash",
            is_active=False,
            is_visible=True,
        )
        with self.assertRaises(PersonMapperError):
            PersonMapper.to_domain(inconsistent)

        empty_field_model = PersonModel(
            username="   ",
            first_name="Bad",
            last_name="Data",
            email="empty@example.com",
            phone="+584120000000",
            password="hash",
            is_active=True,
            is_visible=True,
        )
        with self.assertRaises(PersonMapperError):
            PersonMapper.to_domain(empty_field_model)


if __name__ == "__main__":
    unittest.main()
