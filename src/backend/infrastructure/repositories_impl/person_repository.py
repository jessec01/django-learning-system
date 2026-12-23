from django.db import IntegrityError

from backend.domain.entities.person import Person
from backend.infrastructure.database.models import PersonModel
from backend.infrastructure.errors import PersonMapperError, RepositoryImplError
from backend.infrastructure.mapper import PersonMapper


class PostgresPersonRepository:
    """Implementación concreta de IPersonRepository sobre Django ORM + PersonMapper."""

    def create_person(self, person: Person) -> Person:
        if not isinstance(person, Person):
            raise RepositoryImplError(
                f"Se esperaba una instancia de Person, se recibió {type(person).__name__}"
            )
        try:
            model = PersonMapper.to_model(person)
            model.save()
            return PersonMapper.to_domain(model)
        except (IntegrityError, PersonMapperError, Exception) as exc:
            raise RepositoryImplError(
                f"No se pudo crear la persona '{person.username}': {exc}"
            ) from exc

    def update_person(self, person: Person) -> Person:
        if not isinstance(person, Person):
            raise RepositoryImplError(
                f"Se esperaba una instancia de Person, se recibió {type(person).__name__}"
            )
        try:
            existing = PersonModel.objects.filter(username=person.username).first()
            if existing is None:
                raise RepositoryImplError(
                    f"Persona '{person.username}' no encontrada para actualizar"
                )
            updated = PersonMapper.to_model(person, instance=existing)
            updated.save()
            return PersonMapper.to_domain(updated)
        except RepositoryImplError:
            raise
        except (IntegrityError, PersonMapperError, Exception) as exc:
            raise RepositoryImplError(
                f"No se pudo actualizar la persona '{person.username}': {exc}"
            ) from exc

    def delete_person(self, person: Person) -> Person:
        if not isinstance(person, Person):
            raise RepositoryImplError(
                f"Se esperaba una instancia de Person, se recibió {type(person).__name__}"
            )
        try:
            existing = PersonModel.objects.filter(username=person.username).first()
            if existing is None:
                raise RepositoryImplError(
                    f"Persona '{person.username}' no encontrada para eliminar"
                )
            if person.is_active:
                person.desactive_person()
            updated = PersonMapper.to_model(person, instance=existing)
            updated.save()
            return PersonMapper.to_domain(updated)
        except RepositoryImplError:
            raise
        except (PersonMapperError, Exception) as exc:
            raise RepositoryImplError(
                f"No se pudo desactivar la persona '{person.username}': {exc}"
            ) from exc
