import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parents[3]
SRC_DIR = str(ROOT_DIR / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.application.person.error.identity_error import ApplicationError
from backend.domain.errors.identity_errors import DomainError
from backend.infrastructure.errors import (
    DatabaseError,
    ExternalServiceError,
    InfrastructureError,
    MapperError,
    RepositoryImplError,
    ServerConfigError,
)


class TestDjangoConfigAndErrors(unittest.TestCase):
    def test_infrastructure_exception_hierarchy(self):
        """[Tarea 0] Todas las excepciones de infraestructura heredan de InfrastructureError."""
        for exc_cls in (
            DatabaseError,
            MapperError,
            RepositoryImplError,
            ExternalServiceError,
            ServerConfigError,
        ):
            with self.subTest(exc=exc_cls.__name__):
                self.assertTrue(issubclass(exc_cls, InfrastructureError))
                self.assertFalse(issubclass(exc_cls, DomainError))
                self.assertFalse(issubclass(exc_cls, ApplicationError))

    def test_settings_registers_database_app_and_env_postgres(self):
        """[Tarea 1] settings.py registra database app y lee configuración Postgres desde env."""
        fake_dotenv = type(sys)("dotenv")
        fake_dotenv.load_dotenv = lambda *args, **kwargs: False  # type: ignore[attr-defined]
        extra_modules = {} if "dotenv" in sys.modules else {"dotenv": fake_dotenv}

        with (
            patch.dict(sys.modules, extra_modules),
            patch.dict(
                os.environ,
                {
                    "POSTGRES_DB": "test_db",
                    "POSTGRES_USER": "test_user",
                    "POSTGRES_PASSWORD": "test_password",
                    "POSTGRES_HOST": "db",
                    "DEBUG": "False",
                    "ALLOWED_HOSTS": "localhost,127.0.0.1",
                },
            ),
        ):
            import importlib

            from backend.infrastructure.config import settings

            importlib.reload(settings)
            self.assertIn("backend.infrastructure.database", settings.INSTALLED_APPS)
            self.assertEqual(
                settings.DATABASES["default"]["ENGINE"],
                "django.db.backends.postgresql",
            )
            self.assertEqual(settings.DATABASES["default"]["NAME"], "test_db")
            self.assertEqual(settings.DATABASES["default"]["HOST"], "db")
            self.assertFalse(settings.DEBUG)
            self.assertEqual(settings.ALLOWED_HOSTS, ["localhost", "127.0.0.1"])

    def test_entrypoint_runs_idempotent_migrate_and_execs_cmd(self):
        """[Tarea 1] entrypoint.sh corre migrate --noinput idempotente y mantiene exec $@."""
        entrypoint = ROOT_DIR / "entrypoint.sh"
        dockerfile = ROOT_DIR / "Dockerfile"
        self.assertTrue(entrypoint.is_file())
        ep_text = entrypoint.read_text(encoding="utf-8")
        self.assertIn("python manage.py migrate --noinput", ep_text)
        self.assertIn('exec "$@"', ep_text)

        df_text = dockerfile.read_text(encoding="utf-8")
        self.assertIn("entrypoint.sh", df_text)
        self.assertIn('ENTRYPOINT ["/app/entrypoint.sh"]', df_text)
        self.assertIn("USER 10001", df_text)
