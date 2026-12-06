class ApplicationError(Exception):
    def __init__(self, message):
        self.message = message


class ApplicationPersonError(ApplicationError):
    def __init__(self, message):
        self.message = message
        super().__init__(message)


class DTOError(ApplicationPersonError):
    def __init__(self, message):
        super().__init__(message)


class DTOInError(DTOError):
    def __init__(self, message):
        super().__init__(message)


class DTOOutError(DTOError):
    def __init__(self, message):
        super().__init__(message)


class InterfacesError(ApplicationPersonError):
    def __init__(self, message):
        super().__init__(message)


class InterfaceHasheoError(InterfacesError):
    def __init__(self, message):
        super().__init__(message)


class InterfaceValidateError(InterfacesError):
    def __init__(self, message):
        super().__init__(message)


class UseCaseError(ApplicationPersonError):
    def __init__(self, message):
        super().__init__(message)
