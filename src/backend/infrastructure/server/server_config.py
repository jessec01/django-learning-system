import os
from dataclasses import dataclass
from importlib import import_module
from typing import Any

from backend.infrastructure.errors import ServerConfigError, ServerStartupError

ALLOWED_SERVER_INTERFACES = frozenset({"wsgi", "asgi"})
DEFAULT_SETTINGS_MODULE = "backend.infrastructure.config.settings"


@dataclass(frozen=True, slots=True)
class ServerConfig:
    """Configuración mínima del servidor HTTP (Granian + Django WSGI/ASGI)."""

    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1
    interface: str = "wsgi"
    settings_module: str = DEFAULT_SETTINGS_MODULE

    def __post_init__(self) -> None:
        if not self.host or not self.host.strip():
            raise ServerConfigError("SERVER_HOST no puede estar vacío")
        if not isinstance(self.port, int) or not (1 <= self.port <= 65535):
            raise ServerConfigError(
                f"SERVER_PORT inválido: {self.port}. Debe estar entre 1 y 65535"
            )
        if not isinstance(self.workers, int) or self.workers < 1:
            raise ServerConfigError(
                f"SERVER_WORKERS inválido: {self.workers}. Debe ser >= 1"
            )
        if self.interface not in ALLOWED_SERVER_INTERFACES:
            raise ServerConfigError(
                f"SERVER_INTERFACE inválido: {self.interface}. Permitidos: wsgi, asgi"
            )
        if not self.settings_module or not self.settings_module.strip():
            raise ServerConfigError("DJANGO_SETTINGS_MODULE no puede estar vacío")

    @property
    def app_target(self) -> str:
        return f"backend.infrastructure.config.{self.interface}:application"

    @classmethod
    def from_env(cls) -> "ServerConfig":
        host = os.environ.get("SERVER_HOST", "0.0.0.0")
        raw_port = os.environ.get("SERVER_PORT", "8000")
        raw_workers = os.environ.get("SERVER_WORKERS", "1")
        interface = os.environ.get("SERVER_INTERFACE", "wsgi").strip().lower()
        settings_module = os.environ.get(
            "DJANGO_SETTINGS_MODULE", DEFAULT_SETTINGS_MODULE
        )

        try:
            port = int(raw_port)
        except ValueError as exc:
            raise ServerConfigError(
                f"SERVER_PORT debe ser un entero válido, se recibió: {raw_port!r}"
            ) from exc

        try:
            workers = int(raw_workers)
        except ValueError as exc:
            raise ServerConfigError(
                f"SERVER_WORKERS debe ser un entero válido, se recibió: {raw_workers!r}"
            ) from exc

        return cls(
            host=host,
            port=port,
            workers=workers,
            interface=interface,
            settings_module=settings_module,
        )

    def build_granian_command(self) -> list[str]:
        """Construye el comando mínimo para arrancar Granian."""
        return [
            "granian",
            "--interface",
            self.interface,
            "--host",
            self.host,
            "--port",
            str(self.port),
            "--workers",
            str(self.workers),
            self.app_target,
        ]


def load_server_application(config: ServerConfig | None = None) -> Any:
    """Carga y valida el callable WSGI o ASGI configurado para el servidor."""
    cfg = config if config is not None else ServerConfig.from_env()
    module_path, attr_name = cfg.app_target.split(":", 1)
    try:
        module = import_module(module_path)
        application = getattr(module, attr_name)
    except Exception as exc:
        raise ServerStartupError(
            f"No se pudo cargar el aplicativo {cfg.app_target}: {exc}"
        ) from exc

    if not callable(application):
        raise ServerStartupError(
            f"El objeto {cfg.app_target} no es invocable (callable)"
        )
    return application
