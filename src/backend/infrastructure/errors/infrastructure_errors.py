class InfrastructureError(Exception):
    """Clase base para todas las excepciones de la capa de infraestructura."""

    def __init__(self, message: str = "Error en la capa de infraestructura"):
        self.message = message
        super().__init__(self.message)


class DatabaseError(InfrastructureError):
    """Errores relacionados con conexión, modelos o migraciones de base de datos."""


class MapperError(InfrastructureError):
    """Errores al mapear entre entidades de dominio y modelos de base de datos."""


class PersonMapperError(MapperError):
    """Errores específicos al mapear la entidad Person y PersonModel."""


class RepositoryImplError(InfrastructureError):
    """Errores en implementaciones concretas de repositorios y adaptadores."""


class ExternalServiceError(InfrastructureError):
    """Errores en servicios externos (JWT, proveedores externos, etc.)."""


class ServerConfigError(InfrastructureError):
    """Errores de configuración del servidor o arranque."""
