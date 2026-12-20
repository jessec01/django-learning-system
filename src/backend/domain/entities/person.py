from dataclasses import dataclass, field

from ..errors.identity_errors import (
    EntityEmptyException,
    PersonActiveException,
    PersonAtributeNoneException,
    PersonEqualValueUpdateException,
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
        self.__empty_attribute(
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
        username: str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        password: str | None = None,
    ):

        # primer caso todos los atributos son none
        if (
            username is None
            and first_name is None
            and last_name is None
            and email is None
            and phone is None
            and password is None
        ):
            raise PersonAtributeNoneException()

        change = False
        if username is not None and username != self.username:
            change = True
        if first_name is not None and first_name != self.first_name:
            change = True
        if last_name is not None and last_name != self.last_name:
            change = True
        if email is not None and email != self.email:
            change = True
        if phone is not None and phone != self.phone:
            change = True

        if not change:
            raise PersonEqualValueUpdateException()
        if username is not None:
            self.__empty_attribute({"username": username})
        if first_name is not None:
            self.__empty_attribute({"first_name": first_name})
        if last_name is not None:
            self.__empty_attribute({"last_name": last_name})
        if email is not None:
            self.__empty_attribute({"email": email})
        if phone is not None:
            self.__empty_attribute({"phone": phone})
        if password is not None:
            self.__empty_attribute({"password": password})
        # actualizacion de los datos
        if username is not None:
            self.username = username
        if first_name is not None:
            self.first_name = first_name
        if last_name is not None:
            self.last_name = last_name
        if email is not None:
            self.email = email
        if phone is not None:
            self.phone = phone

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

    def __empty_attribute(self, data: dict[str, str]) -> None:
        for atribute in data.values():
            if atribute is None or not str(atribute).strip():
                raise EntityEmptyException()
