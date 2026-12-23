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
        try:
            encoded = password.encode("utf-8")
        except UnicodeEncodeError:
            return False
        return len(password) >= 6 and len(encoded) <= 72

    def is_hashed(self, value: str) -> bool:
        return isinstance(value, str) and bool(_BCRYPT_HASH_RE.fullmatch(value))

    def hash_password(self, password: str) -> str:
        if not self.validate_password(password):
            raise InterfaceIHasherError(
                "Password inválido para hashear (mínimo 6 caracteres, máximo 72 bytes UTF-8, sin espacios al borde)"
            )
        if self.is_hashed(password):
            raise InterfaceIHasherError("El password ya parece estar hasheado")
        try:
            hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
            return hashed.decode("utf-8")
        except (UnicodeEncodeError, ValueError) as exc:
            raise InterfaceIHasherError(
                f"No se pudo hashear el password: {exc}"
            ) from exc
