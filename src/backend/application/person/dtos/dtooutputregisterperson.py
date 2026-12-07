from dataclasses import dataclass


@dataclass
class DTOOutputRegisterPerson:
    username: str
    email: str
    first_name: str
    last_name: str
    phone: str
