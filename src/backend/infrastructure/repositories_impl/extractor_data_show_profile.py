from collections.abc import Callable, Iterable
from typing import Any

from backend.application.person.error import InterfaceIExtractorDataError
from backend.application.person.interfaces.extractor_data_show_profile import (
    IExtractorDataProfile,
)
from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import DomainError
from backend.infrastructure.errors import PersonMapperError


class ExtractorDataShowProfile(IExtractorDataProfile):
    """Implementación de IExtractorDataProfile compatible con modelo Django ORM o repositorio en memoria."""

    def __init__(
        self,
        model: Any | None = None,
        person_finder: Callable[[str], Person | None] | None = None,
        records: Iterable[Person] | None = None,
    ) -> None:
        self._model = model
        self._person_finder = person_finder
        self._records = records if records is not None else ()

    def extract(self, username: str) -> Person:
        if not isinstance(username, str) or not username.strip():
            raise InterfaceIExtractorDataError(
                "Username inválido para búsqueda de perfil"
            )
        normalized_username = username.strip()
        return self._search_person(normalized_username)

    def _search_person(self, username: str) -> Person:
        if self._model is not None:
            row = self._model.objects.filter(username=username).first()
            if row is None:
                raise InterfaceIExtractorDataError(
                    f"Persona '{username}' no encontrada"
                )
            try:
                from backend.infrastructure.database.models import PersonModel
                from backend.infrastructure.mapper import PersonMapper

                if isinstance(row, PersonModel):
                    return PersonMapper.to_domain(row)

                person = Person(
                    username=row.username,
                    first_name=row.first_name,
                    last_name=row.last_name,
                    email=row.email,
                    phone=row.phone,
                    password=row.password,
                )
                is_active = getattr(row, "is_active", True)
                is_visible = getattr(row, "is_visible", True)
                if not is_active:
                    person.desactive_person()
                elif not is_visible:
                    person.hide_profile()
                return person
            except (PersonMapperError, DomainError) as exc:
                raise InterfaceIExtractorDataError(
                    f"Error al rehidratar perfil desde BD: {exc}"
                ) from exc

        if self._person_finder is not None:
            found = self._person_finder(username)
            if found is None:
                raise InterfaceIExtractorDataError(
                    f"Persona '{username}' no encontrada"
                )
            return found

        for record in self._records:
            if getattr(record, "username", "") == username:
                return record
        raise InterfaceIExtractorDataError(f"Persona '{username}' no encontrada")
