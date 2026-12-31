from backend.application.person.dtos import DtoOutputShowProfile
from backend.application.person.error import UseCaseError
from backend.domain.domainservice.authorize import AuthorizeDomainService
from backend.domain.service.roles import Actions, ResourcePermissions


class UseCaseShowPersons:
    def __init__(
        self,
        extractor_all_persons,
        authorize_service: AuthorizeDomainService | None = None,
    ):
        self.extractor = extractor_all_persons
        self.authorize_service = authorize_service or AuthorizeDomainService()

    def execute(self, actor) -> list[DtoOutputShowProfile]:
        self.authorize_service.privilege_validation(
            actor.person,
            actor.rol,
            ResourcePermissions.PERSON,
            Actions.READ,
        )

        records = self.extractor.extract_all()
        if records is None:
            raise UseCaseError("No se pudo obtener la lista de personas")

        allowed_records = self.authorize_service.filter_visible_persons(actor, records)
        return [
            DtoOutputShowProfile(
                item.first_name,
                item.last_name,
                item.email,
                item.phone,
            )
            for item in allowed_records
        ]
