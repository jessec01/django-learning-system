from backend.domain import entities
from backend.domain.value_objects.person import ValueObjectPerson

from ....domain.repositories import IPersonRepository
from ..dtos import DTOInputRegisterPerson, DTOOutputRegisterPerson
from ..error import InterfaceIHasherError, InterfaceIValidateError
from ..interfaces import IHasher, IValidatePersonRegister


class RegisterPersonUseCase:
    def __init__(
        self,
        register_repository: IPersonRepository,
        hasheo: IHasher,
        validator_person: IValidatePersonRegister,
    ):
        self.register_repository = register_repository
        self.hasheo = hasheo
        self.validator_person = validator_person

    def execute(self, person: DTOInputRegisterPerson) -> None:
        person_validator: ValueObjectPerson = self.validator_person.validate_value(
            person
        )
        is_unique_username: bool = self.validator_person.validate_unique_username(
            person_validator.username
        )
        is_unique_email: bool = self.validator_person.validate_unique_email(
            person_validator.email
        )
        if not is_unique_username:
            raise InterfaceIValidateError("Username already exists")
        if not is_unique_email:
            raise InterfaceIValidateError("Email already exists")
        password_validator = self.hasheo.validate_password(person.password)
        if not password_validator:
            raise InterfaceIHasherError("Invalid password")

        person_clean = ValueObjectPerson(
            username=person_validator.username,
            email=person_validator.email,
            password=person_validator.password,
            first_name=person_validator.first_name,
            last_name=person_validator.last_name,
            phone=person_validator.phone,
        )
        password_hash = self.hasheo.hash_password(person.password)

        new_person = entities.Person(
            username=person_clean.username,
            email=person_clean.email,
            password=password_hash,
            first_name=person_clean.first_name,
            last_name=person_clean.last_name,
            phone=person_clean.phone,
        )
        self.register_repository.create_person(new_person)
        return DTOOutputRegisterPerson(
            new_person.username,
            new_person.email,
            new_person.first_name,
            new_person.last_name,
            new_person.phone,
        )
