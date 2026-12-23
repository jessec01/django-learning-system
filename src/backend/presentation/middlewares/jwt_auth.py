from rest_framework.request import Request

from backend.infrastructure.container import (
    ActorContext,
    get_jwt_service,
    resolve_actor_from_claims,
)
from backend.infrastructure.errors import JWTValidationError


def authenticate_actor(request: Request) -> ActorContext:
    """Extrae y valida el token Bearer JWT y resuelve el ActorContext."""
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise JWTValidationError("Se requiere token Bearer en Authorization")

    token = auth_header[len("Bearer ") :].strip()
    if not token:
        raise JWTValidationError("Token Bearer vacío")

    claims = get_jwt_service().verify_token(token, expected_type="access")
    return resolve_actor_from_claims(claims)
