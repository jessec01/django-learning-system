from typing import Protocol

from backend.domain.entities.person import Person


class IExtraerDataLogin(Protocol):
    def extract_data_login(self, email: str) -> Person | None:
        pass

    def __search_person(self, email: str) -> bool:
        pass
