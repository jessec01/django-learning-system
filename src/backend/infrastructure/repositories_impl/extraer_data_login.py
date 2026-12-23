from collections.abc import Callable, Iterable

from backend.application.person.error.identity_error import (
    InterfaceIExtraerDataLoginError,
)
from backend.domain.entities.person import Person


class ExtraerDataLoginAdapter:
    """Adaptador de IExtraerDataLogin desacoplada del ORM concreto."""

    def __init__(
        self,
        person_finder: Callable[[str], Person | None] | None = None,
        records: Iterable[Person] | None = None,
    ) -> None:
        self._person_finder = person_finder
        self._records = records if records is not None else ()

    def extract_data_login(self, email: str) -> Person | None:
        if not isinstance(email, str) or not email.strip():
            raise InterfaceIExtraerDataLoginError("Email inválido para búsqueda")
        normalized_email = email.strip().lower()
        return self._search_person(normalized_email)

    def _search_person(self, email: str) -> Person | None:
        if self._person_finder is not None:
            return self._person_finder(email)

        for record in self._records:
            raw_email = getattr(record, "email", None)
            if not isinstance(raw_email, str) or not raw_email.strip():
                raise InterfaceIExtraerDataLoginError(
                    "Registro corrupto: email nulo o inválido"
                )
            if raw_email.strip().lower() == email:
                return record
        return None
