from typing import Protocol

from backend.domain.value_objects.person import ValueObjectPerson

from ..dtos import DTOInputLoginPerson


class IValidatePersonLogin(Protocol):
    def validate_value(self, value: DTOInputLoginPerson) -> ValueObjectPerson:
        pass

    def __validate_email(self, email: str):
        pass

    def __validate_password(self, password: str):
        pass
