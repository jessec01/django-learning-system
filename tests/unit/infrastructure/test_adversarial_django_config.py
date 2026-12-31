import importlib
import os
import subprocess
import sys
import tempfile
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


class TestAdversarialDjangoConfig(unittest.TestCase):
    """Tests adversariales para Tarea 0 + Tarea 1 (settings, entrypoint y errores de infraestructura)."""

    ENTRYPOINT = ROOT_DIR / "entrypoint.sh"
    DOCKERFILE = ROOT_DIR / "Dockerfile"

    def _run_entrypoint_sim(
        self,
        args: list[str],
        postgres_db: str = "",
        migrate_exit_code: int = 0,
    ) -> subprocess.CompletedProcess:
        """Ejecuta entrypoint.sh real con un binario falso de python/granian en PATH."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            bin_dir = tmp / "bin"
            bin_dir.mkdir()

            fake_python = bin_dir / "python"
            fake_python.write_text(
                f"#!/bin/sh\necho \"PYTHON_CALLED:$*\"\nexit {migrate_exit_code}\n",
                encoding="utf-8",
            )
            fake_python.chmod(0o755)

            fake_granian = bin_dir / "granian"
            fake_granian.write_text(
                "#!/bin/sh\necho \"GRANIAN_STARTED:$*\"\nexit 0\n",
                encoding="utf-8",
            )
            fake_granian.chmod(0o755)

            env = os.environ.copy()
            env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"
            if postgres_db:
                env["POSTGRES_DB"] = postgres_db
            else:
                env.pop("POSTGRES_DB", None)

            return subprocess.run(
                [str(self.ENTRYPOINT), *args],
                env=env,
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )

    def test_adversarial_entrypoint_fail_closed_if_migrate_fails(self):
        """[Fail-Closed] Si migrate --noinput falla, NO debe arrancar granian."""
        res = self._run_entrypoint_sim(
            ["granian", "--interface", "wsgi"],
            postgres_db="learning_db",
            migrate_exit_code=1,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("PYTHON_CALLED:manage.py migrate --noinput", res.stdout)
        self.assertNotIn("GRANIAN_STARTED", res.stdout)

    def test_adversarial_entrypoint_runs_migrate_when_postgres_db_set(self):
        """[Idempotencia] Con POSTGRES_DB definido y granian, corre migrate antes de granian."""
        res = self._run_entrypoint_sim(
            ["granian", "--interface", "wsgi"],
            postgres_db="learning_db",
            migrate_exit_code=0,
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        lines = res.stdout.strip().splitlines()
        self.assertEqual(lines[0], "PYTHON_CALLED:manage.py migrate --noinput")
        self.assertTrue(lines[1].startswith("GRANIAN_STARTED:"))

    def test_adversarial_entrypoint_skips_migrate_for_shell_or_no_db(self):
        """[Aislamiento] Sin POSTGRES_DB o con sh -c, no bloquea ni intenta migrar."""
        res_no_db = self._run_entrypoint_sim(["granian", "--port", "8000"], postgres_db="")
        self.assertEqual(res_no_db.returncode, 0)
        self.assertNotIn("PYTHON_CALLED", res_no_db.stdout)
        self.assertIn("GRANIAN_STARTED:--port 8000", res_no_db.stdout)

        res_sh = self._run_entrypoint_sim(
            ["sh", "-c", "echo SHELL_OK"], postgres_db="learning_db"
        )
        self.assertEqual(res_sh.returncode, 0)
        self.assertNotIn("PYTHON_CALLED", res_sh.stdout)
        self.assertIn("SHELL_OK", res_sh.stdout)

    def test_adversarial_dockerfile_sets_executable_entrypoint_before_non_root_user(self):
        """[Blue Team] entrypoint.sh debe copiarse con permisos 755 antes de USER 10001."""
        df_text = self.DOCKERFILE.read_text(encoding="utf-8")
        self.assertIn("--chmod=755 entrypoint.sh", df_text)
        self.assertLess(df_text.index("entrypoint.sh"), df_text.index("USER 10001"))

    def test_adversarial_settings_parsing_and_no_hardcoded_db_password(self):
        """[Seguridad Config] DEBUG='0'/'False' no activa debug; ALLOWED_HOSTS sin vacíos."""
        fake_dotenv = type(sys)("dotenv")
        fake_dotenv.load_dotenv = lambda *args, **kwargs: False  # type: ignore[attr-defined]
        extra_modules = {} if "dotenv" in sys.modules else {"dotenv": fake_dotenv}

        with (
            patch.dict(sys.modules, extra_modules),
            patch.dict(
                os.environ,
                {
                    "DEBUG": "0",
                    "ALLOWED_HOSTS": " , example.com , , localhost ",
                    "POSTGRES_PASSWORD": "",
                },
            ),
        ):
            from backend.infrastructure.config import settings

            importlib.reload(settings)
            self.assertFalse(settings.DEBUG)
            self.assertEqual(settings.ALLOWED_HOSTS, ["example.com", "localhost"])
            self.assertEqual(settings.DATABASES["default"]["PASSWORD"], "")
            self.assertEqual(
                settings.INSTALLED_APPS.count("backend.infrastructure.database"), 1
            )

    def test_adversarial_infrastructure_errors_preserve_message_and_isolation(self):
        """[Contención] Errores de infraestructura preservan mensaje sin mezclarse con Domain/App."""
        for exc_cls in (
            DatabaseError,
            MapperError,
            RepositoryImplError,
            ExternalServiceError,
            ServerConfigError,
        ):
            err = exc_cls("fallo_infra_controlado")
            self.assertIsInstance(err, InfrastructureError)
            self.assertNotIsInstance(err, DomainError)
            self.assertNotIsInstance(err, ApplicationError)
            self.assertEqual(str(err), "fallo_infra_controlado")
