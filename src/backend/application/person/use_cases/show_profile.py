from backend.application.person.dtos import DtoOutputShowProfile
from backend.application.person.error import InterfaceIExtractorDataError
from backend.application.person.interfaces.extractor_data_show_profile import (
    IExtractorDataProfile,
)
from backend.domain.entities import Person


class UseCaseShowProfile:
    def __init__(self, ExtractorDataProfile: IExtractorDataProfile):
        self.extractor = ExtractorDataProfile

    def execute(self, actor):
        data_person_db: Person = self.extractor.extract(actor.username)
        if data_person_db is None:
            raise InterfaceIExtractorDataError("Persona no encontrada")
        data_person_db.validate_active_entities_person()
        data_person_db.validate_visible_entities_person()
        return DtoOutputShowProfile(
            data_person_db.first_name,
            data_person_db.last_name,
            data_person_db.email,
            data_person_db.phone,
        )
