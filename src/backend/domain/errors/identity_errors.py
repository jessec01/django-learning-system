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


class PersonUpdateProfileException(PersonException):
    def __init__(self, message: str = "Error al actualizar el perfil"):
        self.message = message
        super().__init__(self.message)


class PersonAtributeNoneException(PersonUpdateProfileException):
    def __init__(self, message: str = "El atributo no puede ser null"):
        self.message = message
        super().__init__(self.message)


class PersonEqualValueUpdateException(PersonUpdateProfileException):
    def __init__(
        self,
        message: str = "Ningun atributo cambio, no se envio informacion para actualizar",
    ):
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


class DomainServiceException(DomainError):
    pass


class AuthorizeDomainServiceException(DomainServiceException):
    def __init__(self, message: str = ""):
        self.message = message
        super().__init__(self.message)


class PrivilegeAuthDomainServiceException(AuthorizeDomainServiceException):
    def __init__(self, message: str = ""):
        self.message = message
        super().__init__(self.message)


class PermissionAuthDomainServiceException(AuthorizeDomainServiceException):
    def __init__(self, message: str = ""):
        self.message = message
        super().__init__(self.message)


class AuthorizeDomainServiceException(DomainError):
    def __init__(self, message: str = ""):
        self.message = message
        super().__init__(self.message)


class NotFoundRolDomainServiceException(AuthorizeDomainServiceException):
    def __init__(self, message: str = ""):
        self.message = message
        super().__init__(self.message)
