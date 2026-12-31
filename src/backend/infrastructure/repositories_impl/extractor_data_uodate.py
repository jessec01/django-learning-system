from collections.abc import Callable, Iterable
from typing import Any

from backend.application.person.error.identity_error import InterfacesError
from backend.application.person.interfaces.extractor_data_update import (
    IExtractorDataUpdate,
)
from backend.domain.entities.person import Person


class ExtractorDataUpdateImpl(IExtractorDataUpdate):
    """Implementación de IExtractorDataUpdate compatible con modelo Django ORM o repositorio en memoria."""

    def __init__(
        self,
        model: Any | None = None,
        person_finder: Callable[[str], Person | None] | None = None,
        records: Iterable[Person] | None = None,
    ) -> None:
        self._model = model
        self._person_finder = person_finder
        self._records = records if records is not None else ()

    def extraction_data_update(self, username: str) -> Person:
        if not isinstance(username, str) or not username.strip():
            raise InterfacesError("Username inválido para búsqueda en actualización")

        normalized_username = username.strip()
        person = self._search_person(normalized_username)
        if person is None:
            raise InterfacesError(
                f"Persona con username '{normalized_username}' no encontrada"
            )
        return person

    def _search_person(self, username: str) -> Person | None:
        if self._model is not None:
            row = self._model.objects.filter(username=username).first()
            if row is None:
                return None
            from backend.infrastructure.database.models import PersonModel
            from backend.infrastructure.mapper import PersonMapper

            if isinstance(row, PersonModel):
                return PersonMapper.to_domain(row)
            return Person(
                username=row.username,
                first_name=row.first_name,
                last_name=row.last_name,
                email=row.email,
                phone=row.phone,
                password=row.password,
            )

        if self._person_finder is not None:
            return self._person_finder(username)

        for record in self._records:
            if getattr(record, "username", "") == username:
                return record
        return None
