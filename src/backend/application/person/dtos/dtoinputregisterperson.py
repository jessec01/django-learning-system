from dataclasses import dataclass


@dataclass(frozen=True)
class DTOInputRegisterPerson:
    first_name: str
    last_name: str
    username: str
    email: str
    password: str
    phone: str
