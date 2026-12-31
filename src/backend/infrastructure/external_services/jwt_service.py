from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import jwt
from django.conf import settings

from backend.infrastructure.errors import (
    JWTConfigurationError,
    JWTExpiredError,
    JWTGenerationError,
    JWTValidationError,
)

ALLOWED_JWT_ALGORITHMS = frozenset({"HS256", "HS384", "HS512"})


@dataclass(frozen=True, slots=True)
class JWTConfig:
    """Configuración del servicio JWT desacoplada para pruebas y producción."""

    signing_key: str
    algorithm: str = "HS256"
    access_lifetime: timedelta = timedelta(minutes=15)
    refresh_lifetime: timedelta = timedelta(days=7)
    rotate_refresh_tokens: bool = True
    user_id_claim: str = "user_id"
    auth_header_type: str = "Bearer"

    @classmethod
    def from_django_settings(cls) -> "JWTConfig":
        simple_jwt = getattr(settings, "SIMPLE_JWT", {}) or {}
        signing_key = simple_jwt.get("SIGNING_KEY") or getattr(
            settings, "SECRET_KEY", ""
        )
        algorithm = simple_jwt.get("ALGORITHM", "HS256")
        access_lifetime = simple_jwt.get("ACCESS_TOKEN_LIFETIME", timedelta(minutes=15))
        refresh_lifetime = simple_jwt.get("REFRESH_TOKEN_LIFETIME", timedelta(days=7))
        rotate_refresh = bool(simple_jwt.get("ROTATE_REFRESH_TOKENS", True))
        user_id_claim = simple_jwt.get("USER_ID_CLAIM", "user_id")
        header_types = simple_jwt.get("AUTH_HEADER_TYPES", ("Bearer",))
        auth_header_type = header_types[0] if header_types else "Bearer"
        return cls(
            signing_key=str(signing_key),
            algorithm=str(algorithm),
            access_lifetime=access_lifetime,
            refresh_lifetime=refresh_lifetime,
            rotate_refresh_tokens=rotate_refresh,
            user_id_claim=str(user_id_claim),
            auth_header_type=str(auth_header_type),
        )


class JWTService:
    """Servicio externo para emisión, verificación y rotación de tokens JWT."""

    def __init__(self, config: JWTConfig | None = None) -> None:
        self.config = config if config is not None else JWTConfig.from_django_settings()
        self._validate_config()

    def _validate_config(self) -> None:
        if not self.config.signing_key or not self.config.signing_key.strip():
            raise JWTConfigurationError("SIGNING_KEY de JWT no puede estar vacío")
        if self.config.algorithm not in ALLOWED_JWT_ALGORITHMS:
            raise JWTConfigurationError(
                f"Algoritmo JWT no soportado: {self.config.algorithm}"
            )
        if self.config.access_lifetime.total_seconds() <= 0:
            raise JWTConfigurationError(
                "ACCESS_TOKEN_LIFETIME debe ser mayor a 0 segundos"
            )
        if self.config.refresh_lifetime.total_seconds() <= 0:
            raise JWTConfigurationError(
                "REFRESH_TOKEN_LIFETIME debe ser mayor a 0 segundos"
            )

    def _encode_token(
        self,
        subject: str | int,
        token_type: str,
        lifetime: timedelta,
        role: str | None = None,
        extra_claims: dict[str, Any] | None = None,
    ) -> str:
        if subject is None or not str(subject).strip():
            raise JWTGenerationError("El sujeto (subject) del JWT no puede estar vacío")

        now = datetime.now(UTC)
        payload: dict[str, Any] = {
            "token_type": token_type,
            "sub": str(subject),
            self.config.user_id_claim: subject,
            "jti": uuid4().hex,
            "iat": now,
            "exp": now + lifetime,
        }
        if role is not None:
            payload["role"] = role
        if extra_claims:
            reserved_claims = {
                "token_type",
                "exp",
                "iat",
                "jti",
                "sub",
                "role",
                self.config.user_id_claim,
            }
            for key, value in extra_claims.items():
                if key in reserved_claims:
                    raise JWTGenerationError(
                        f"Claim reservado no sobrescribible en JWT: {key}"
                    )
                payload[key] = value

        try:
            return jwt.encode(
                payload,
                self.config.signing_key,
                algorithm=self.config.algorithm,
            )
        except Exception as exc:
            raise JWTGenerationError(f"No se pudo generar el token JWT: {exc}") from exc

    def generate_tokens(
        self,
        subject: str | int,
        role: str | None = None,
        extra_claims: dict[str, Any] | None = None,
    ) -> dict[str, str]:
        """Genera el par de tokens access y refresh."""
        access = self._encode_token(
            subject=subject,
            token_type="access",
            lifetime=self.config.access_lifetime,
            role=role,
            extra_claims=extra_claims,
        )
        refresh = self._encode_token(
            subject=subject,
            token_type="refresh",
            lifetime=self.config.refresh_lifetime,
            role=role,
            extra_claims=extra_claims,
        )
        return {
            "access": access,
            "refresh": refresh,
            "token_type": self.config.auth_header_type,
        }

    def verify_token(self, token: str, expected_type: str = "access") -> dict[str, Any]:
        """Verifica firma, expiración y tipo del token JWT."""
        if not isinstance(token, str) or not token.strip():
            raise JWTValidationError("El token JWT no puede estar vacío")

        try:
            payload = jwt.decode(
                token,
                self.config.signing_key,
                algorithms=[self.config.algorithm],
                options={"require": ["exp", "iat", "jti", "token_type", "sub"]},
            )
        except jwt.ExpiredSignatureError as exc:
            raise JWTExpiredError("El token JWT ha expirado") from exc
        except jwt.InvalidTokenError as exc:
            raise JWTValidationError(f"Token JWT inválido: {exc}") from exc

        actual_type = payload.get("token_type")
        if actual_type != expected_type:
            raise JWTValidationError(
                f"Tipo de token inválido: se esperaba '{expected_type}' y se recibió '{actual_type}'"
            )
        return payload

    def refresh_access_token(self, refresh_token: str) -> dict[str, str]:
        """Valida un refresh token y emite un nuevo access token (y refresh si rota)."""
        payload = self.verify_token(refresh_token, expected_type="refresh")
        subject = payload.get(self.config.user_id_claim, payload.get("sub"))
        role = payload.get("role")
        reserved = {
            "token_type",
            "sub",
            self.config.user_id_claim,
            "jti",
            "iat",
            "exp",
            "role",
        }
        extra_claims = {k: v for k, v in payload.items() if k not in reserved}

        new_access = self._encode_token(
            subject=subject,
            token_type="access",
            lifetime=self.config.access_lifetime,
            role=role,
            extra_claims=extra_claims or None,
        )
        new_refresh = (
            self._encode_token(
                subject=subject,
                token_type="refresh",
                lifetime=self.config.refresh_lifetime,
                role=role,
                extra_claims=extra_claims or None,
            )
            if self.config.rotate_refresh_tokens
            else refresh_token
        )
        return {
            "access": new_access,
            "refresh": new_refresh,
            "token_type": self.config.auth_header_type,
        }
