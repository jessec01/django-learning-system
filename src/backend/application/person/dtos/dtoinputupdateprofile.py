from dataclasses import dataclass


@dataclass
class DTOInputUpdateProfile:
    username: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None
    phone: str | None = None
