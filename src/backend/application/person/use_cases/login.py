from backend.application.person.dtos import DTOInputLoginPerson, DTOOutputLoginPerson
from backend.application.person.error import (
    InterfaceIPasswordComparatorError,
    InterfaceIValidatePersonLogin,
)
from backend.application.person.interfaces import (
    IExtraerDataLogin,
    IPasswordComparator,
    IValidatePersonLogin,
)


class LoginPersonUseCase:
    def __init__(
        self,
        extractor_data: IExtraerDataLogin,
        password_comparator: IPasswordComparator,
        validator_person: IValidatePersonLogin,
    ):
        self.extractor_data = extractor_data
        self.validator_person = validator_person
        self.password_comparator = password_comparator

    def execute(self, person: DTOInputLoginPerson) -> DTOOutputLoginPerson:
        input_data_login_clean = self.validator_person.validate_value(person)
        data_login = self.extractor_data.extract_data_login(
            input_data_login_clean.email
        )
        if not data_login:
            raise InterfaceIValidatePersonLogin("El email no existe")
        if not self.password_comparator.check_hash(
            input_data_login_clean.password, data_login.password
        ):
            raise InterfaceIPasswordComparatorError("La contraseña es incorrecta")
        return DTOOutputLoginPerson(
            email=data_login.email,
            username=data_login.username,
        )
