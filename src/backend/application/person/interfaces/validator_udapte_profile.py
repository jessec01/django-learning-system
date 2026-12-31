from typing import Protocol

from backend.domain.value_objects.person import ValueObjectPerson


class IValidatorUpdatePerson(Protocol):
    def validate_update_person(
        self,
        username: str | None,
        first_name: str | None,
        last_name: str | None,
        email: str | None,
        phone: str | None,
    ) -> ValueObjectPerson:
        pass

    def __validate_first_name(self, first_name: str | None) -> None:
        pass

    def __validate_last_name(self, last_name: str | None) -> None:
        pass

    def __validate_email(self, email: str | None) -> None:
        pass

    def __validate_phone(self, phone: str | None) -> None:
        pass

    def __validate_password(self, password: str | None) -> None:
        pass
