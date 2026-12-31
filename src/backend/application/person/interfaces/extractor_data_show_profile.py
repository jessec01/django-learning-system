from typing import Protocol

from backend.domain.entities.person import Person


class IExtractorDataProfile(Protocol):
    def extract(self, username: str) -> Person:
        pass
