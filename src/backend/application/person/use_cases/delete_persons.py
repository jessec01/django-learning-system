from backend.application.person.error import InterfaceIExtractorDataError
from backend.application.person.interfaces.extractor_data_show_profile import (
    IExtractorDataProfile,
)
from backend.domain.domainservice.authorize import AuthorizeDomainService
from backend.domain.repositories import IPersonRepository
from backend.domain.service.roles import Actions, ResourcePermissions, Rols


class UseCaseDeletePersons:
    def __init__(
        self,
        repository: IPersonRepository,
        extractor: IExtractorDataProfile,
        authorize_service: AuthorizeDomainService | None = None,
    ):
        self.repository = repository
        self.extractor = extractor
        self.authorize_service = authorize_service or AuthorizeDomainService()

    def execute(
        self,
        actor,
        target_username: str,
        target_rol: Rols,
    ) -> None:
        self.authorize_service.privilege_validation(
            actor.person,
            actor.rol,
            ResourcePermissions.PERSON,
            Actions.DELETE,
        )

        target_person = self.extractor.extract(target_username)
        if target_person is None:
            raise InterfaceIExtractorDataError("Persona no encontrada")

        self.authorize_service.authorize_delete_target(actor, target_person, target_rol)
        target_person.desactive_person()
        self.repository.delete_person(target_person)
