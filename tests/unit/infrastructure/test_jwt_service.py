import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import django
import jwt
from django.conf import settings

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SRC_PATH = str(PROJECT_ROOT / "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.infrastructure.config.settings")
django.setup()

from backend.infrastructure.errors import (  # noqa: E402
    ExternalServiceError,
    JWTConfigurationError,
    JWTExpiredError,
    JWTGenerationError,
    JWTValidationError,
)
from backend.infrastructure.external_services import JWTConfig, JWTService  # noqa: E402


class TestJWTService(unittest.TestCase):
    """Pruebas unitarias de la Tarea 4: configuración JWT en Django y JWTService."""

    def test_django_settings_include_drf_and_simple_jwt_config(self) -> None:
        """settings.py debe registrar DRF, SimpleJWT y la configuración SIMPLE_JWT."""
        self.assertIn("rest_framework", settings.INSTALLED_APPS)
        self.assertIn("rest_framework_simplejwt", settings.INSTALLED_APPS)
        self.assertEqual(
            settings.REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"],
            ("rest_framework_simplejwt.authentication.JWTAuthentication",),
        )
        self.assertIn("ACCESS_TOKEN_LIFETIME", settings.SIMPLE_JWT)
        self.assertIn("REFRESH_TOKEN_LIFETIME", settings.SIMPLE_JWT)
        self.assertIn("SIGNING_KEY", settings.SIMPLE_JWT)
        self.assertEqual(settings.SIMPLE_JWT["ALGORITHM"], "HS256")

    def test_generate_and_verify_access_and_refresh_tokens(self) -> None:
        """JWTService debe emitir access y refresh tokens válidos con subject y rol."""
        service = JWTService()
        tokens = service.generate_tokens(subject=101, role="Owner")

        self.assertEqual(tokens["token_type"], "Bearer")
        self.assertIn("access", tokens)
        self.assertIn("refresh", tokens)

        access_payload = service.verify_token(tokens["access"], expected_type="access")
        self.assertEqual(access_payload["user_id"], 101)
        self.assertEqual(access_payload["sub"], "101")
        self.assertEqual(access_payload["role"], "Owner")
        self.assertEqual(access_payload["token_type"], "access")

        refresh_payload = service.verify_token(tokens["refresh"], expected_type="refresh")
        self.assertEqual(refresh_payload["user_id"], 101)
        self.assertEqual(refresh_payload["token_type"], "refresh")

    def test_token_type_confusion_is_rejected(self) -> None:
        """Un refresh token no debe aceptarse como access ni viceversa."""
        service = JWTService()
        tokens = service.generate_tokens(subject="jesse_dev", role="Admin")

        with self.assertRaises(JWTValidationError):
            service.verify_token(tokens["refresh"], expected_type="access")

        with self.assertRaises(JWTValidationError):
            service.verify_token(tokens["access"], expected_type="refresh")

    def test_expired_and_tampered_tokens_raise_specific_errors(self) -> None:
        """Tokens expirados lanzan JWTExpiredError y alterados lanzan JWTValidationError."""
        config = JWTConfig(
            signing_key="test-secret-key-for-jwt-unit-tests-only",
            algorithm="HS256",
            access_lifetime=timedelta(minutes=5),
            refresh_lifetime=timedelta(days=1),
        )
        service = JWTService(config=config)

        now = datetime.now(timezone.utc)
        expired_token = jwt.encode(
            {
                "token_type": "access",
                "sub": "1",
                "user_id": 1,
                "jti": "expired-jti",
                "iat": now - timedelta(minutes=10),
                "exp": now - timedelta(minutes=5),
            },
            config.signing_key,
            algorithm=config.algorithm,
        )
        with self.assertRaises(JWTExpiredError):
            service.verify_token(expired_token, expected_type="access")

        tokens = service.generate_tokens(subject=1)
        tampered = tokens["access"][:-4] + "xxxx"
        with self.assertRaises(JWTValidationError):
            service.verify_token(tampered, expected_type="access")

        with self.assertRaises(JWTValidationError):
            service.verify_token("   ", expected_type="access")

    def test_refresh_access_token_rotates_and_preserves_claims(self) -> None:
        """refresh_access_token valida el refresh y genera un nuevo par válido."""
        service = JWTService()
        tokens = service.generate_tokens(
            subject=55,
            role="Super Admin",
            extra_claims={"username": "super_user"},
        )
        refreshed = service.refresh_access_token(tokens["refresh"])

        new_payload = service.verify_token(refreshed["access"], expected_type="access")
        self.assertEqual(new_payload["user_id"], 55)
        self.assertEqual(new_payload["role"], "Super Admin")
        self.assertEqual(new_payload["username"], "super_user")
        self.assertNotEqual(refreshed["access"], tokens["access"])

    def test_invalid_config_or_claims_raise_jwt_exceptions(self) -> None:
        """Configuración o claims reservados inválidos lanzan excepciones de ExternalServiceError."""
        with self.assertRaises(JWTConfigurationError):
            JWTService(JWTConfig(signing_key="   "))

        with self.assertRaises(JWTConfigurationError):
            JWTService(JWTConfig(signing_key="secret", algorithm="NONE"))

        with self.assertRaises(JWTConfigurationError):
            JWTService(
                JWTConfig(
                    signing_key="secret",
                    access_lifetime=timedelta(seconds=0),
                )
            )

        service = JWTService(JWTConfig(signing_key="secret"))
        with self.assertRaises(JWTGenerationError):
            service.generate_tokens(subject="   ")

        with self.assertRaises(ExternalServiceError):
            service.generate_tokens(subject=1, extra_claims={"exp": 9999999999})

        with self.assertRaises(JWTGenerationError):
            service.generate_tokens(
                subject=1,
                role="Student",
                extra_claims={"role": "Owner"},
            )

        with self.assertRaises(JWTGenerationError):
            service.generate_tokens(
                subject=1,
                role="Student",
                extra_claims={"user_id": 999},
            )


if __name__ == "__main__":
    unittest.main()
