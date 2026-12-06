class DomainError(Exception):
    pass


class ValueObjectException(DomainError):
    pass


class UsernameException(ValueObjectException):
    pass


class FirstNameException(ValueObjectException):
    pass


class LastNameException(ValueObjectException):
    pass


class PhoneException(ValueObjectException):
    pass


class EmailException(ValueObjectException):
    pass


class PasswordException(ValueObjectException):
    pass


class EntityException(DomainError):
    pass


class EntityEmptyException(EntityException):
    def __init__(self, message: str = "El atributo no puede estar vacio"):
        self.message = message
        super().__init__(self.message)


class PersonException(EntityException):
    pass


class PersonVisibleException(PersonException):
    def __init__(self, message: str = "El perfil de la persona no esta visible"):
        self.message = message
        super().__init__(self.message)


class PersonInactiveException(PersonException):
    def __init__(self, message: str = "La entidad persona no esta activa"):
        self.message = message
        super().__init__(self.message)


class PersonActiveException(PersonException):
    def __init__(self, message: str = "La entidad persona esta activa"):
        self.message = message
        super().__init__(self.message)


class PersonHideException(PersonException):
    def __init__(self, message: str = "La entidad persona no esta oculta"):
        self.message = message
        super().__init__(self.message)
