from typing import Protocol


class IHasher(Protocol):
    """Interface para hashing de contraseñas."""

    def validate_password(self, password: str) -> bool:
        pass

    def hash_password(self, password: str) -> str:
        pass
