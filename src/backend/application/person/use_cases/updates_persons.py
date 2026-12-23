from backend.application.person.dtos.dtoinputupdateprofile import (
    DTOInputUpdateProfile,
)
from backend.application.person.dtos.dtooutputupdateprofile import (
    DTOOutputUpdateProfile,
)
from backend.application.person.interfaces.extractor_data_update import (
    IExtractorDataUpdate,
)
from backend.application.person.interfaces.validator_udapte_profile import (
    IValidatorUpdatePerson,
)
from backend.domain.domainservice.authorize import AuthorizeDomainService
from backend.domain.repositories import IPersonRepository
from backend.domain.service.roles import Actions, ResourcePermissions, Rols


class UseCaseUpdatePersons:
    def __init__(
        self,
        repository: IPersonRepository,
        validator_input: IValidatorUpdatePerson,
        extractor: IExtractorDataUpdate,
        authorize_service: AuthorizeDomainService | None = None,
    ):
        self.repository = repository
        self.validator_input = validator_input
        self.extractor = extractor
        self.authorize_service = authorize_service or AuthorizeDomainService()

    def execute(
        self,
        actor,
        target_username: str,
        dtoinput: DTOInputUpdateProfile,
        target_rol: Rols,
    ) -> DTOOutputUpdateProfile:
        self.authorize_service.privilege_validation(
            actor.person,
            actor.rol,
            ResourcePermissions.PERSON,
            Actions.UPDATE,
        )

        data_clean = self.validator_input.validate_update_person(
            dtoinput.username,
            dtoinput.first_name,
            dtoinput.last_name,
            dtoinput.email,
            dtoinput.phone,
        )
        target_person = self.extractor.extraction_data_update(target_username)

        self.authorize_service.authorize_update_target(actor, target_person, target_rol)

        target_person.validate_update_person(
            username=data_clean.username,
            first_name=data_clean.first_name,
            last_name=data_clean.last_name,
            email=data_clean.email,
            phone=data_clean.phone,
        )
        self.repository.update_person(target_person)

        return DTOOutputUpdateProfile(
            target_person.username,
            target_person.first_name,
            target_person.last_name,
            target_person.email,
            target_person.phone,
            "",
        )
