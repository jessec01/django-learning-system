from dataclasses import dataclass


@dataclass
class DTOOutputPerson:
    username: str
    email: str
    first_name: str
    last_name: str
    phone: str
