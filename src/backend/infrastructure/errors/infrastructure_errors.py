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


class JWTServiceError(ExternalServiceError):
    """Error base del servicio externo de JWT."""


class JWTConfigurationError(JWTServiceError):
    """Error en la configuración del servicio JWT."""


class JWTGenerationError(JWTServiceError):
    """Error al generar o firmar un token JWT."""


class JWTValidationError(JWTServiceError):
    """Error al validar o decodificar un token JWT."""


class JWTExpiredError(JWTValidationError):
    """El token JWT ha expirado."""


class ServerConfigError(InfrastructureError):
    """Errores de configuración del servidor o arranque."""


class ServerStartupError(ServerConfigError):
    """Errores al cargar el aplicativo WSGI/ASGI o verificar el arranque del servidor."""
