from typing import Protocol

from src.backend.domain.entities.person import Person


class IExtraerDataLogin(Protocol):
    def extract_data_login(self, email: str) -> Person:
        pass

    def __search_person(self, email: str) -> bool:
        pass
