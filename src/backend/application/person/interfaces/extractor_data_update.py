from typing import Protocol

from backend.domain.entities.person import Person


class IExtractorDataUpdate(Protocol):
    def extraction_data_update(self, username) -> Person:
        pass
