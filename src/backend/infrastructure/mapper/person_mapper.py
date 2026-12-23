from datetime import datetime
from typing import Any

from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import DomainError
from backend.infrastructure.database.models import PersonModel
from backend.infrastructure.errors import PersonMapperError


class PersonMapper:
    """
    Mapper bidireccional entre la entidad lógica de dominio `Person`
    y el modelo de persistencia `PersonModel` (que incluye id, created_at, updated_at).
    """

    @staticmethod
    def to_model(
        entity: Person,
        instance: PersonModel | None = None,
    ) -> PersonModel:
        """Convierte una entidad de dominio Person en un PersonModel de BD."""
        if not isinstance(entity, Person):
            raise PersonMapperError(
                f"Se esperaba una instancia de Person, se recibió {type(entity).__name__}"
            )

        if instance is not None:
            if not isinstance(instance, PersonModel):
                raise PersonMapperError(
                    f"Se esperaba una instancia de PersonModel, se recibió {type(instance).__name__}"
                )
            instance.username = entity.username
            instance.first_name = entity.first_name
            instance.last_name = entity.last_name
            instance.email = entity.email
            instance.phone = entity.phone
            instance.password = entity.password
            instance.is_active = entity.is_active
            instance.is_visible = entity.is_visible
            return instance

        return PersonModel(
            username=entity.username,
            first_name=entity.first_name,
            last_name=entity.last_name,
            email=entity.email,
            phone=entity.phone,
            password=entity.password,
            is_active=entity.is_active,
            is_visible=entity.is_visible,
        )

    @staticmethod
    def to_domain(model: PersonModel) -> Person:
        """Rehidrata una entidad de dominio Person a partir de un PersonModel."""
        if not isinstance(model, PersonModel):
            raise PersonMapperError(
                f"Se esperaba una instancia de PersonModel, se recibió {type(model).__name__}"
            )

        if not model.is_active and model.is_visible:
            raise PersonMapperError(
                "Estado inconsistente en BD: una persona inactiva no puede estar visible"
            )

        try:
            person = Person(
                username=model.username,
                first_name=model.first_name,
                last_name=model.last_name,
                email=model.email,
                phone=model.phone,
                password=model.password,
            )
            if not model.is_active:
                person.desactive_person()
            elif not model.is_visible:
                person.hide_profile()
            return person
        except DomainError as exc:
            raise PersonMapperError(
                f"Datos inválidos al mapear PersonModel a Person: {exc}"
            ) from exc

    @staticmethod
    def to_persistence_dict(
        entity: Person,
        record_id: int | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> dict[str, Any]:
        """Serializa una entidad Person al formato de registro de BD con metadatos."""
        if not isinstance(entity, Person):
            raise PersonMapperError(
                f"Se esperaba una instancia de Person, se recibió {type(entity).__name__}"
            )

        return {
            "id": record_id,
            "username": entity.username,
            "first_name": entity.first_name,
            "last_name": entity.last_name,
            "email": entity.email,
            "phone": entity.phone,
            "password": entity.password,
            "is_active": entity.is_active,
            "is_visible": entity.is_visible,
            "created_at": created_at,
            "updated_at": updated_at,
        }

    @staticmethod
    def from_model_to_dict(model: PersonModel) -> dict[str, Any]:
        """Extrae el diccionario completo de BD (incluyendo id, created_at, updated_at)."""
        if not isinstance(model, PersonModel):
            raise PersonMapperError(
                f"Se esperaba una instancia de PersonModel, se recibió {type(model).__name__}"
            )

        return {
            "id": model.id,
            "username": model.username,
            "first_name": model.first_name,
            "last_name": model.last_name,
            "email": model.email,
            "phone": model.phone,
            "password": model.password,
            "is_active": model.is_active,
            "is_visible": model.is_visible,
            "created_at": model.created_at,
            "updated_at": model.updated_at,
        }
