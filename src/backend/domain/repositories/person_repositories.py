from typing import Protocol, runtime_checkable

from src.backend.domain.entities.person import Person


@runtime_checkable
class IPersonRepository(Protocol):
    def create_person(self, person: Person):
        pass

    def update_person(self, person: Person):
        pass

    def delete_person(self, person: Person):
        pass
