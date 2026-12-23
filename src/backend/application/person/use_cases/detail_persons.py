from backend.application.person.dtos import DtoOutputShowProfile
from backend.application.person.error import InterfaceIExtractorDataError
from backend.application.person.interfaces.extractor_data_show_profile import (
    IExtractorDataProfile,
)
from backend.domain.domainservice.authorize import AuthorizeDomainService
from backend.domain.service.roles import Actions, ResourcePermissions, Rols


class UseCaseDetailPersons:
    def __init__(
        self,
        extractor_data_profile: IExtractorDataProfile,
        authorize_service: AuthorizeDomainService | None = None,
    ):
        self.extractor = extractor_data_profile
        self.authorize_service = authorize_service or AuthorizeDomainService()

    def execute(
        self,
        actor,
        target_username: str,
        target_rol: Rols | None = None,
    ) -> DtoOutputShowProfile:
        self.authorize_service.privilege_validation(
            actor.person,
            actor.rol,
            ResourcePermissions.PERSON,
            Actions.READ,
        )

        target_person = self.extractor.extract(target_username)
        if target_person is None:
            raise InterfaceIExtractorDataError("Persona no encontrada")

        self.authorize_service.authorize_detail_target(actor, target_person, target_rol)
        target_person.validate_visible_entities_person()

        return DtoOutputShowProfile(
            target_person.first_name,
            target_person.last_name,
            target_person.email,
            target_person.phone,
        )
