from backend.application.person.dtos.dtoinputupdateprofile import DTOInputUpdateProfile
from backend.application.person.dtos.dtooutputupdateprofile import (
    DTOOutputUpdateProfile,
)
from backend.application.person.error import (
    InterfaceIExtractorDataError,
)
from backend.application.person.interfaces import (
    IValidatorUpdatePerson,
)
from backend.application.person.interfaces.extractor_data_update import (
    IExtractorDataUpdate,
)
from backend.domain.repositories import IPersonRepository
from backend.domain.value_objects.person import ValueObjectPerson


class UpdateProfileUseCase:
    def __init__(
        self,
        validator_input: IValidatorUpdatePerson,
        extractor: IExtractorDataUpdate,
        repository: IPersonRepository,
    ):

        self.validator_input: IValidatorUpdatePerson = validator_input
        self.extractor: IExtractorDataUpdate = extractor
        self.repository: IPersonRepository = repository

    def execute(self, actor, dtoinput: DTOInputUpdateProfile):
        """Update profile"""
        # definir el orden de las tareas
        # 1. validar la entrada
        data_clean: ValueObjectPerson = self.validator_input.validate_update_person(
            dtoinput.username,
            dtoinput.first_name,
            dtoinput.last_name,
            dtoinput.email,
            dtoinput.phone,
        )
        # 2 validar que el correo exista
        data_db = self.extractor.extraction_data_update(actor.username)
        if data_db is None:
            raise InterfaceIExtractorDataError("Persona no encontrada")

        # 3 actualizamos
        person = data_db
        person.validate_visible_entities_person()
        person.validate_update_person(
            data_clean.username,
            data_clean.first_name,
            data_clean.last_name,
            data_clean.email,
            data_clean.phone,
        )
        self.repository.update_person(person)
        return DTOOutputUpdateProfile(
            person.username,
            person.first_name,
            person.last_name,
            person.email,
            person.phone,
        )
