from typing import Protocol

from backend.domain.value_objects.person import ValueObjectPerson

from ..dtos import DTOInputRegisterPerson


class IValidatePersonRegister(Protocol):
    def validate_value(self, value: DTOInputRegisterPerson) -> ValueObjectPerson:
        pass

    def validate_unique_username(self, username: str) -> bool:
        pass

    def validate_unique_email(self, email: str) -> bool:
        pass

    def __validate_username(self, username: str) -> bool:
        pass

    def __validate_email(self, email: str) -> bool:
        pass

    def __validate_first_name(self, first_name: str) -> bool:
        pass

    def __validate_last_name(self, last_name: str) -> bool:
        pass

    def __validate_phone(self, phone: str) -> bool:
        pass
