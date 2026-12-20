import re

from pydantic import BaseModel, Field, ValidationError

from backend.application.person.dtos.dtoinputupdateprofile import DTOInputUpdateProfile
from backend.application.person.error.identity_error import InterfaceIValidateError

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{2,50}$")
_NAME_RE = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ0-9 ]{2,50}$")
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_PHONE_RE = re.compile(r"^\+[0-9]{12}$")


class _UpdateProfileSchema(BaseModel):
    username: str | None = Field(default=None, min_length=2, max_length=50)
    first_name: str | None = Field(default=None, min_length=2, max_length=50)
    last_name: str | None = Field(default=None, min_length=2, max_length=50)
    email: str | None = Field(default=None, min_length=5, max_length=50)
    phone: str | None = Field(default=None, min_length=13, max_length=13)


class ValidatorUpdateProfile:
    """Validador en doble capa (regex/sanitización + Pydantic v2) para actualización parcial de perfil."""

    def validate_update_person(
        self,
        username: DTOInputUpdateProfile | str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        email: str | None = None,
        phone: str | None = None,
    ) -> DTOInputUpdateProfile:
        if isinstance(username, DTOInputUpdateProfile):
            dto = username
            raw_username = dto.username
            raw_first_name = dto.first_name
            raw_last_name = dto.last_name
            raw_email = dto.email
            raw_phone = dto.phone
        else:
            raw_username = username
            raw_first_name = first_name
            raw_last_name = last_name
            raw_email = email
            raw_phone = phone

        # Capa 1: sanitización y regex solo en los atributos que no son None
        clean_username = self._validate_username(raw_username)
        clean_first_name = self._validate_first_name(raw_first_name)
        clean_last_name = self._validate_last_name(raw_last_name)
        clean_email = self._validate_email(raw_email)
        clean_phone = self._validate_phone(raw_phone)

        # Capa 2: validación final con Pydantic v2 (ignora automáticamente los None)
        try:
            validated = _UpdateProfileSchema(
                username=clean_username,
                first_name=clean_first_name,
                last_name=clean_last_name,
                email=clean_email,
                phone=clean_phone,
            )
        except ValidationError as exc:
            raise InterfaceIValidateError(
                f"Error de validación Pydantic en update_profile: {exc}"
            ) from exc

        return DTOInputUpdateProfile(
            username=validated.username,
            first_name=validated.first_name,
            last_name=validated.last_name,
            email=validated.email,
            phone=validated.phone,
        )

    def _validate_username(self, username: str | None) -> str | None:
        if username is None:
            return None
        if not isinstance(username, str):
            raise InterfaceIValidateError("Username debe ser str")
        cleaned = username.strip()
        if not _USERNAME_RE.fullmatch(cleaned):
            raise InterfaceIValidateError(f"Username inválido: {username!r}")
        return cleaned

    def _validate_first_name(self, first_name: str | None) -> str | None:
        if first_name is None:
            return None
        if not isinstance(first_name, str):
            raise InterfaceIValidateError("First name debe ser str")
        cleaned = first_name.strip()
        if not _NAME_RE.fullmatch(cleaned):
            raise InterfaceIValidateError(f"First name inválido: {first_name!r}")
        return cleaned

    def _validate_last_name(self, last_name: str | None) -> str | None:
        if last_name is None:
            return None
        if not isinstance(last_name, str):
            raise InterfaceIValidateError("Last name debe ser str")
        cleaned = last_name.strip()
        if not _NAME_RE.fullmatch(cleaned):
            raise InterfaceIValidateError(f"Last name inválido: {last_name!r}")
        return cleaned

    def _validate_email(self, email: str | None) -> str | None:
        if email is None:
            return None
        if not isinstance(email, str):
            raise InterfaceIValidateError("Email debe ser str")
        cleaned = email.strip().lower()
        if len(cleaned) > 50 or not _EMAIL_RE.fullmatch(cleaned):
            raise InterfaceIValidateError(f"Email inválido: {email!r}")
        return cleaned

    def _validate_phone(self, phone: str | None) -> str | None:
        if phone is None:
            return None
        if not isinstance(phone, str):
            raise InterfaceIValidateError("Phone debe ser str")
        cleaned = phone.strip()
        if not _PHONE_RE.fullmatch(cleaned):
            raise InterfaceIValidateError(f"Phone inválido: {phone!r}")
        return cleaned
