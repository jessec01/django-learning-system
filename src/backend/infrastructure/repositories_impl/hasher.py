import re

import bcrypt

from backend.application.person.error.identity_error import InterfaceIHasherError
from backend.application.person.interfaces import IHasher

_BCRYPT_HASH_RE = re.compile(r"^\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}$")


class HasherAdapter(IHasher):
    """Adaptador de IHasher usando bcrypt."""

    def validate_password(self, password: str) -> bool:
        if not isinstance(password, str):
            return False
        if not password or password.strip() != password:
            return False
        return 6 <= len(password) <= 72

    def is_hashed(self, value: str) -> bool:
        return isinstance(value, str) and bool(_BCRYPT_HASH_RE.fullmatch(value))

    def hash_password(self, password: str) -> str:
        if not self.validate_password(password):
            raise InterfaceIHasherError(
                "Password inválido para hashear (debe tener entre 6 y 72 caracteres sin espacios al borde)"
            )
        if self.is_hashed(password):
            raise InterfaceIHasherError("El password ya parece estar hasheado")
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
        return hashed.decode("utf-8")
