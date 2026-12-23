import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SRC_PATH = str(PROJECT_ROOT / "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

from backend.infrastructure.errors import (  # noqa: E402
    InfrastructureError,
    ServerConfigError,
)
from backend.infrastructure.server import (  # noqa: E402
    DEFAULT_SETTINGS_MODULE,
    ServerConfig,
    load_server_application,
)


class TestServerConfig(unittest.TestCase):
    """Pruebas unitarias de la Tarea 5: configuración mínima del server."""

    def test_default_server_config_and_granian_command(self) -> None:
        """ServerConfig por defecto debe coincidir con el comando mínimo de Granian."""
        with patch.dict(os.environ, {}, clear=True):
            cfg = ServerConfig.from_env()

        self.assertEqual(cfg.host, "0.0.0.0")
        self.assertEqual(cfg.port, 8000)
        self.assertEqual(cfg.workers, 1)
        self.assertEqual(cfg.interface, "wsgi")
        self.assertEqual(cfg.settings_module, DEFAULT_SETTINGS_MODULE)
        self.assertEqual(
            cfg.build_granian_command(),
            [
                "granian",
                "--interface",
                "wsgi",
                "--host",
                "0.0.0.0",
                "--port",
                "8000",
                "--workers",
                "1",
                "backend.infrastructure.config.wsgi:application",
            ],
        )

    def test_load_wsgi_and_asgi_applications(self) -> None:
        """load_server_application debe cargar callables válidos para WSGI y ASGI."""
        wsgi_app = load_server_application(ServerConfig(interface="wsgi"))
        asgi_app = load_server_application(ServerConfig(interface="asgi"))

        self.assertTrue(callable(wsgi_app))
        self.assertTrue(callable(asgi_app))

    def test_invalid_server_config_raises_server_config_error(self) -> None:
        """Parámetros inválidos deben lanzar ServerConfigError (InfrastructureError)."""
        with self.assertRaises(ServerConfigError):
            ServerConfig(host="  ")

        with self.assertRaises(ServerConfigError):
            ServerConfig(port=70000)

        with self.assertRaises(ServerConfigError):
            ServerConfig(workers=0)

        with self.assertRaises(ServerConfigError):
            ServerConfig(interface="fastcgi")

        with patch.dict(os.environ, {"SERVER_PORT": "not_a_port"}, clear=True):
            with self.assertRaises(InfrastructureError):
                ServerConfig.from_env()


if __name__ == "__main__":
    unittest.main()
