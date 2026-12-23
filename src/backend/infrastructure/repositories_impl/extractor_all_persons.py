from backend.domain.entities.person import Person
from backend.domain.service.roles import Rols
from backend.infrastructure.database.models import PersonModel
from backend.infrastructure.errors import RepositoryImplError
from backend.infrastructure.mapper import PersonMapper


class ExtractorAllPersonsAdapter:
    """Extrae todas las personas persistidas como tuplas (Person, Rols)."""

    def extract_all(self) -> list[tuple[Person, Rols]]:
        try:
            rows = PersonModel.objects.prefetch_related("person_roles__role").all()
            result: list[tuple[Person, Rols]] = []
            for row in rows:
                person = PersonMapper.to_domain(row)
                first_link = row.person_roles.first()
                rol_enum = (
                    Rols[first_link.role.code]
                    if first_link is not None
                    and first_link.role.code in Rols.__members__
                    else Rols.STUDENT
                )
                result.append((person, rol_enum))
            return result
        except Exception as exc:
            raise RepositoryImplError(
                f"No se pudo extraer la lista de personas: {exc}"
            ) from exc
