from dataclasses import dataclass


@dataclass(frozen=True)
class DTOInputLoginPerson:
    email: str
    password: str
