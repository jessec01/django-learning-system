class ApplicationError(Exception):
    """Clase base para todos los errores de la aplicacion"""

    def __init__(self, message):
        self.message = message


class ApplicationPersonError(ApplicationError):
    """Clase base para todos los errores de la aplicacion de personas"""

    def __init__(self, message):
        self.message = message
        super().__init__(message)


class DTOError(ApplicationPersonError):
    """Clase base para todos los errores de los DTOs"""

    def __init__(self, message):
        super().__init__(message)


class DTOInError(DTOError):
    """Clase base para todos los errores de los DTOs de entrada"""

    def __init__(self, message):
        super().__init__(message)


class DTOOutError(DTOError):
    """Clase base para todos los errores de los DTOs de salida"""

    def __init__(self, message):
        super().__init__(message)


class InterfacesError(ApplicationPersonError):
    """Clase base para todos los errores de las interfaces"""

    def __init__(self, message):
        super().__init__(message)


class InterfaceIExtraerDataLoginError(InterfacesError):
    """Clase para errores de extraccion de datos del loginn"""

    def __init__(self, message):
        super().__init__(message)


class InterfaceIHasherError(InterfacesError):
    def __init__(self, message):
        super().__init__(message)


class InterfaceIPasswordComparatorError(InterfacesError):
    """Clase para errores de comparacion de contraseñas"""

    def __init__(self, message):
        super().__init__(message)


class InterfaceIValidatePersonLogin(InterfacesError):
    """Clase para errores de validacion de persona login"""

    def __init__(self, message):
        super().__init__(message)


class InterfaceIValidatePersonRegister(InterfacesError):
    """Clase para errores de validacion registro persona"""

    def __init__(self, message):
        super().__init__(message)


class InterfaceIValidateError(InterfacesError):
    def __init__(self, message):
        super().__init__(message)


class InterfaceIValidateUpdatePersonError(InterfacesError):
    def __init__(self, message):
        super().__init__(message)


class InterfaceIExtractorDataUpdateError(InterfacesError):
    def __init__(self, message):
        super().__init__(message)


class UseCaseError(ApplicationPersonError):
    def __init__(self, message):
        super().__init__(message)
