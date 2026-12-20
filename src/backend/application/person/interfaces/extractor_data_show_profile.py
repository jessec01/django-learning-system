from typing import Protocol


class IExtractorDataProfile(Protocol):
    def extract(self, username: str):
        pass
