from backend.application.person.dtos.dtoinputupdateprofile import DTOInputUpdateProfile
from backend.application.person.dtos.dtooutputupdateprofile import (
    DTOOutputUpdateProfile,
)
from backend.application.person.error import (
    InterfaceIExtractorDataUpdateError,
    InterfaceIValidateUpdatePersonError,
)
from backend.application.person.interfaces import IValidatorUpdatePerson
from backend.application.person.interfaces.extractor_data_update import (
    IExtractorDataUpdate,
)
from backend.domain.value_objects.person import ValueObjectPerson


class UpdateProfileUseCase:
    def __init__(
        self, validator_input: IValidatorUpdatePerson, extractor: IExtractorDataUpdate
    ):

        self.validator_input: IValidatorUpdatePerson = validator_input
        self.extractor: IExtractorDataUpdate = extractor

    def execute(self, actor, dtoinput: DTOInputUpdateProfile):
        """Update profile"""
        # definir el orden de las tareas
        # 1. validar la entrada
        data_clean: ValueObjectPerson = self.validator_input.validator_data(dtoinput)
        # 2 validar que el correo exista
        data_db = self.extractor.extraction_data_update(actor.username)
        if data_db is None:
            raise InterfaceIExtractorDataUpdateError("Persona no encontrada")

        # 3 actualizamos
        person = data_db
        if not person.is_hide_visible_profile():
            raise InterfaceIValidateUpdatePersonError("el perfil esta oculto")

        self.update_person(data_clean)
        self.savedb.save(person)
        return DTOOutputUpdateProfile(person.salida())
