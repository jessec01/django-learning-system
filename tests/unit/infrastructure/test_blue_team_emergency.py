import re
import subprocess
import unittest
from pathlib import Path


class TestBlueTeamEmergency(unittest.TestCase):
    ROOT_DIR = Path(__file__).resolve().parents[3]
    DOCKERFILE = ROOT_DIR / "Dockerfile"
    DOCKERIGNORE = ROOT_DIR / ".dockerignore"
    UV_LOCK = ROOT_DIR / "uv.lock"

    def _read_dockerfile_lines(self) -> list[str]:
        self.assertTrue(self.DOCKERFILE.is_file(), msg="Falta Dockerfile en la raíz.")
        return [
            line.strip()
            for line in self.DOCKERFILE.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]

    def test_dockerfile_ends_with_non_root_user(self):
        """[Checklist 1] El último USER del Dockerfile no debe ser root ni UID 0."""
        lines = self._read_dockerfile_lines()
        user_directives = [
            line.split(None, 1)[1].strip()
            for line in lines
            if line.upper().startswith("USER ")
        ]
        self.assertTrue(
            user_directives,
            msg="Dockerfile no define ningún USER no-root.",
        )
        last_user = user_directives[-1].split(":")[0].lower()
        self.assertNotIn(
            last_user,
            {"root", "0"},
            msg=f"El último USER del Dockerfile es '{user_directives[-1]}' (debe ser no-root).",
        )

    def test_no_copy_dot_or_secret_leaks_and_dockerignore_valid(self):
        """[Checklist 2] Sin COPY . ., sin .env en capas y con .dockerignore validado."""
        lines = self._read_dockerfile_lines()
        joined = "\n".join(lines)

        self.assertIsNone(
            re.search(r"^(COPY|ADD)\s+\.\s+\.", joined, flags=re.IGNORECASE | re.MULTILINE),
            msg="Anti-patrón detectado: COPY/ADD . . en Dockerfile.",
        )
        self.assertIsNone(
            re.search(r"(COPY|ADD)\s+[^\n]*\.env\b", joined, flags=re.IGNORECASE),
            msg="Anti-patrón detectado: copia de .env en Dockerfile.",
        )
        self.assertIsNone(
            re.search(r"\brm\s+[^\n]*\.env\b", joined, flags=re.IGNORECASE),
            msg="Anti-patrón detectado: rm .env deja el secreto en la capa anterior.",
        )
        self.assertIsNone(
            re.search(r"\bcurl\b[^\n]*>>", joined, flags=re.IGNORECASE),
            msg="Anti-patrón detectado: curl redirigido a archivo en build history.",
        )

        self.assertTrue(self.DOCKERIGNORE.is_file(), msg="Falta .dockerignore en la raíz.")
        ignore_entries = {
            line.strip().rstrip("/")
            for line in self.DOCKERIGNORE.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        }
        for required_ignore in (".env", ".venv"):
            self.assertIn(
                required_ignore,
                ignore_entries,
                msg=f"Falta '{required_ignore}' en .dockerignore.",
            )

    def test_dependencies_no_cache_and_apt_cleanup(self):
        """[Checklist 3] Instalación sin caché y limpieza de /var/lib/apt/lists/* si usa apt."""
        lines = self._read_dockerfile_lines()
        joined = "\n".join(lines)

        if "uv sync" in joined:
            self.assertTrue(
                "UV_NO_CACHE=1" in joined or "--no-cache" in joined,
                msg="uv sync debe ejecutarse con UV_NO_CACHE=1 o --no-cache.",
            )
        if "pip install" in joined:
            self.assertIn(
                "--no-cache-dir",
                joined,
                msg="pip install debe usar --no-cache-dir.",
            )
        if "apt-get install" in joined:
            self.assertIn(
                "/var/lib/apt/lists/*",
                joined,
                msg="apt-get install debe limpiar /var/lib/apt/lists/*.",
            )

    def test_uv_lock_exists_and_is_committed(self):
        """[Checklist 4] uv.lock debe existir y estar commiteado/rastreado en git."""
        self.assertTrue(
            self.UV_LOCK.is_file(),
            msg="Falta uv.lock en la raíz (ejecuta 'uv lock' y commitéalo).",
        )
        git_check = subprocess.run(
            ["git", "ls-files", "--error-unmatch", "uv.lock"],
            cwd=self.ROOT_DIR,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            git_check.returncode,
            0,
            msg="uv.lock existe pero no está rastreado/commiteado en git.",
        )
