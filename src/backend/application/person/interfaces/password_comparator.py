from typing import Protocol


class IPasswordComparator(Protocol):
    def check_hash(self, password: str, hash: str) -> bool:
        pass
