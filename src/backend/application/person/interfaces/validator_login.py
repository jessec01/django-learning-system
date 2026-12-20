from typing import Protocol

from ..dtos import DTOInputLoginPerson


class IValidatePersonLogin(Protocol):
    def validate_value(self, value: DTOInputLoginPerson) -> DTOInputLoginPerson:
        pass

    def __validate_email(self, email: str):
        pass

    def __validate_password(self, password: str):
        pass
