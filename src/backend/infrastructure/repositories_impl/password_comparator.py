import bcrypt

from backend.application.person.error.identity_error import (
    InterfaceIPasswordComparatorError,
)
from backend.application.person.interfaces import IPasswordComparator


class PasswordComparator(IPasswordComparator):
    """Implementación de IPasswordComparator usando bcrypt."""

    def check_hash(self, password: str, hash: str) -> bool:
        if not isinstance(password, str) or not isinstance(hash, str):
            raise InterfaceIPasswordComparatorError(
                "Password y hash deben ser cadenas de texto"
            )
        if not password or not hash:
            return False

        if not hash.startswith(("$2a$", "$2b$", "$2y$")):
            return False

        try:
            return bcrypt.checkpw(password.encode("utf-8"), hash.encode("utf-8"))
        except ValueError:
            return False
