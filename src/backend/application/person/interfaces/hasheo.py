from typing import Protocol


class Hasheo(Protocol):
    def validate_password(self, password: str) -> bool:
        pass

    def hash_password(self, password: str) -> str:
        pass
