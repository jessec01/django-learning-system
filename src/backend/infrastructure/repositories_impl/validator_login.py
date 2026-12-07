import re

from pydantic import BaseModel, Field, ValidationError

from backend.application.person.dtos.dtoinputloginperson import DTOInputLoginPerson
from backend.application.person.error.identity_error import (
    InterfaceIValidatePersonLogin,
)

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


class LoginInputSchema(BaseModel):
    email: str = Field(min_length=5, max_length=50)
    password: str = Field(min_length=1, max_length=128)


class PersonLoginValidator:
    """Validador en doble capa para login: sanitización/regex y Pydantic v2."""

    def validate_value(self, value: DTOInputLoginPerson) -> DTOInputLoginPerson:
        if not isinstance(value, DTOInputLoginPerson):
            raise InterfaceIValidatePersonLogin("Se esperaba un DTOInputLoginPerson")

        # Capa 1: sanitización y regex
        clean_email = self._validate_email(value.email)
        clean_password = self._validate_password(value.password)

        # Capa 2: validación de esquema con Pydantic v2
        try:
            validated = LoginInputSchema(
                email=clean_email,
                password=clean_password,
            )
        except ValidationError as exc:
            raise InterfaceIValidatePersonLogin(
                f"Error de validación Pydantic en login: {exc}"
            ) from exc

        return DTOInputLoginPerson(
            email=validated.email,
            password=validated.password,
        )

    def _validate_email(self, email: str) -> str:
        if not isinstance(email, str):
            raise InterfaceIValidatePersonLogin("Email debe ser str")
        cleaned = email.strip().lower()
        if len(cleaned) > 50 or not _EMAIL_RE.fullmatch(cleaned):
            raise InterfaceIValidatePersonLogin(f"Email inválido: {email!r}")
        return cleaned

    def _validate_password(self, password: str) -> str:
        if not isinstance(password, str):
            raise InterfaceIValidatePersonLogin("Password debe ser str")
        if not password or not password.strip():
            raise InterfaceIValidatePersonLogin("Password no puede estar vacío")
        if _CONTROL_CHARS_RE.search(password):
            raise InterfaceIValidatePersonLogin(
                "Password contiene caracteres de control no permitidos"
            )
        if len(password) > 128:
            raise InterfaceIValidatePersonLogin("Password excede longitud segura")
        return password
