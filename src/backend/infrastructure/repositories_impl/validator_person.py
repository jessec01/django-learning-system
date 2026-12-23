import re
from collections.abc import Iterable

from pydantic import BaseModel, Field, ValidationError

from backend.application.person.dtos import DTOInputRegisterPerson
from backend.application.person.error import InterfaceIValidateError
from backend.domain.value_objects.person import ValueObjectPerson

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{2,50}$")
_NAME_RE = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ0-9 ]{2,50}$")
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_PHONE_RE = re.compile(r"^\+[0-9]{12}$")


class _PersonInputSchema(BaseModel):
    first_name: str = Field(min_length=2, max_length=50)
    last_name: str = Field(min_length=2, max_length=50)
    username: str = Field(min_length=2, max_length=50)
    email: str = Field(min_length=5, max_length=50)
    password: str = Field(min_length=6, max_length=50)
    phone: str = Field(min_length=13, max_length=13)


class PersonRegisterValidator:
    """Validador en doble capa: sanitización/regex primero y Pydantic después."""

    def __init__(self, existing_records: Iterable | None = None) -> None:
        self.existing_records = existing_records if existing_records is not None else ()

    def validate_value(
        self, value: DTOInputRegisterPerson
    ) -> ValueObjectPerson:
        if not isinstance(value, DTOInputRegisterPerson):
            raise InterfaceIValidateError("Se esperaba un DTOInputRegisterPerson")

        # Capa 1: sanitización y regex por campo
        clean_username = self._validate_username(value.username)
        clean_email = self._validate_email(value.email)
        clean_first_name = self._validate_first_name(value.first_name)
        clean_last_name = self._validate_last_name(value.last_name)
        clean_phone = self._validate_phone(value.phone)

        if (
            not isinstance(value.password, str)
            or value.password.strip() != value.password
        ):
            raise InterfaceIValidateError("Password inválido")

        # Capa 2: validación de esquema con Pydantic sobre los datos limpios
        try:
            validated = _PersonInputSchema(
                first_name=clean_first_name,
                last_name=clean_last_name,
                username=clean_username,
                email=clean_email,
                password=value.password,
                phone=clean_phone,
            )
        except ValidationError as exc:
            raise InterfaceIValidateError(
                f"Error de validación Pydantic: {exc}"
            ) from exc

        return ValueObjectPerson(
            username=validated.username,
            first_name=validated.first_name,
            last_name=validated.last_name,
            email=validated.email,
            phone=validated.phone,
            password=validated.password,
        )

    def validate_unique_username(self, username: str) -> bool:
        return not any(
            getattr(record, "username", None) == username
            for record in self.existing_records
        )

    def validate_unique_email(self, email: str) -> bool:
        return not any(
            getattr(record, "email", None) == email for record in self.existing_records
        )

    def _validate_username(self, username: str) -> str:
        if not isinstance(username, str):
            raise InterfaceIValidateError("Username debe ser str")
        cleaned = username.strip()
        if not _USERNAME_RE.fullmatch(cleaned):
            raise InterfaceIValidateError(f"Username inválido: {username!r}")
        return cleaned

    def _validate_email(self, email: str) -> str:
        if not isinstance(email, str):
            raise InterfaceIValidateError("Email debe ser str")
        cleaned = email.strip().lower()
        if len(cleaned) > 50 or not _EMAIL_RE.fullmatch(cleaned):
            raise InterfaceIValidateError(f"Email inválido: {email!r}")
        return cleaned

    def _validate_first_name(self, first_name: str) -> str:
        if not isinstance(first_name, str):
            raise InterfaceIValidateError("First name debe ser str")
        cleaned = first_name.strip()
        if not _NAME_RE.fullmatch(cleaned):
            raise InterfaceIValidateError(f"First name inválido: {first_name!r}")
        return cleaned

    def _validate_last_name(self, last_name: str) -> str:
        if not isinstance(last_name, str):
            raise InterfaceIValidateError("Last name debe ser str")
        cleaned = last_name.strip()
        if not _NAME_RE.fullmatch(cleaned):
            raise InterfaceIValidateError(f"Last name inválido: {last_name!r}")
        return cleaned

    def _validate_phone(self, phone: str) -> str:
        if not isinstance(phone, str):
            raise InterfaceIValidateError("Phone debe ser str")
        cleaned = phone.strip()
        if not _PHONE_RE.fullmatch(cleaned):
            raise InterfaceIValidateError(f"Phone inválido: {phone!r}")
        return cleaned
