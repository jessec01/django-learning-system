from dataclasses import dataclass, field

from ..errors.identity_errors import (
    EntityEmptyException,
    PersonActiveException,
    PersonHideException,
    PersonInactiveException,
    PersonVisibleException,
)


@dataclass(slots=True)
class Person:
    username: str
    first_name: str
    last_name: str
    email: str
    phone: str
    password: str = field(repr=False)
    __is_active: bool = field(default=True, init=False, repr=False)
    __is_visible: bool = field(default=True, init=False, repr=False)

    def __post_init__(self):
        self.__empty_attibute(
            {
                "username": self.username,
                "first_name": self.first_name,
                "last_name": self.last_name,
                "email": self.email,
                "phone": self.phone,
                "password": self.password,
            }
        )

    @property
    def is_active(self) -> bool:
        return self.__is_active

    @property
    def is_visible(self) -> bool:
        return self.__is_visible

    # rules_business
    def validate_active_entities_person(self):
        """validate_active_entities_person"""
        if not self.__is_active:
            raise PersonInactiveException()

    def validate_visible_entities_person(self):
        """validate_visible_entities_person"""
        if not self.__is_visible:
            raise PersonVisibleException()

    def validate_update_person(
        self,
        username: str,
        first_name: str,
        last_name: str,
        email: str,
        phone: str,
        password: str,
    ):
        self.validate_active_entities_person()
        self.validate_visible_entities_person()
        self.__empty_attibute(
            {
                "username": username,
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "phone": phone,
                "password": password,
            }
        )
        self.username = username
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.phone = phone
        self.password: str = password

    def desactive_person(self):
        if not self.__is_active:
            raise PersonInactiveException()
        self.__is_active = False
        self.__is_visible = False

    def active_person(self):
        if self.__is_active:
            raise PersonActiveException()
        self.__is_active = True

    def hide_profile(self):
        self.validate_active_entities_person()
        if not self.__is_visible:
            raise PersonHideException()
        self.__is_visible = False

    def visible_profile(self):
        self.validate_active_entities_person()
        if self.__is_visible:
            raise PersonVisibleException()
        self.__is_visible = True

    def __empty_attibute(self, data: dict[str, str]) -> None:
        for atribute in data.values():
            if atribute is None or not str(atribute).strip():
                raise EntityEmptyException()
