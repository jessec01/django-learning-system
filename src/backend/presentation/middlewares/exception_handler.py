from typing import Any

from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_default_exception_handler

from backend.application.person.error.identity_error import (
    InterfacesError,
    UseCaseError,
)
from backend.domain.errors.identity_errors import DomainError
from backend.infrastructure.errors import (
    InfrastructureError,
    JWTExpiredError,
    JWTValidationError,
)


def _error_payload(code: str, message: str) -> dict[str, str]:
    return {"code": code, "message": message}


def custom_exception_handler(
    exc: Exception, context: dict[str, Any]
) -> Response:
    """
    Manejador centralizado de excepciones por orden de capa y jerarquía:
    - Capa Dominio (DomainError) -> 400 Bad Request
    - Capa Aplicación (UseCaseError / InterfacesError) -> 400 Bad Request
    - Autenticación JWT inválida/expirada -> 401 Unauthorized
    - Excepciones estándar DRF -> status DRF normalizado
    - Capa Infraestructura (InfrastructureError) y errores inesperados -> 503 Service Unavailable
    """
    if isinstance(exc, DomainError):
        message = str(exc).strip() or exc.__class__.__name__
        return Response(
            _error_payload(exc.__class__.__name__, message),
            status=status.HTTP_400_BAD_REQUEST,
        )

    if isinstance(exc, (UseCaseError, InterfacesError)):
        message = str(exc).strip() or exc.__class__.__name__
        return Response(
            _error_payload(exc.__class__.__name__, message),
            status=status.HTTP_400_BAD_REQUEST,
        )

    if isinstance(exc, (JWTExpiredError, JWTValidationError)):
        message = str(exc).strip() or exc.__class__.__name__
        return Response(
            _error_payload(exc.__class__.__name__, message),
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if isinstance(exc, APIException):
        response = drf_default_exception_handler(exc, context)
        if response is not None:
            detail = (
                response.data.get("detail")
                if isinstance(response.data, dict) and "detail" in response.data
                else str(exc)
            )
            response.data = _error_payload(exc.__class__.__name__, str(detail))
            return response

    if isinstance(exc, InfrastructureError):
        message = str(exc).strip() or "Error en servicio de infraestructura"
        return Response(
            _error_payload(exc.__class__.__name__, message),
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    return Response(
        _error_payload(
            "InternalServerError",
            "Servicio temporalmente no disponible",
        ),
        status=status.HTTP_503_SERVICE_UNAVAILABLE,
    )
