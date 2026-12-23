from dataclasses import dataclass
from typing import Any

from django.db import connection

from backend.application.person.use_cases.delete_persons import UseCaseDeletePersons
from backend.application.person.use_cases.detail_persons import UseCaseDetailPersons
from backend.application.person.use_cases.login import LoginPersonUseCase
from backend.application.person.use_cases.register_person import RegisterPersonUseCase
from backend.application.person.use_cases.show_persons import UseCaseShowPersons
from backend.application.person.use_cases.show_profile import UseCaseShowProfile
from backend.application.person.use_cases.update_profile import UpdateProfileUseCase
from backend.application.person.use_cases.updates_persons import UseCaseUpdatePersons
from backend.domain.entities.person import Person
from backend.domain.service.roles import Rols
from backend.infrastructure.database.models import PersonModel, PersonRoleModel
from backend.infrastructure.errors import DatabaseError, RepositoryImplError
from backend.infrastructure.external_services import JWTService
from backend.infrastructure.mapper import PersonMapper
from backend.infrastructure.repositories_impl.extractor_all_persons import (
    ExtractorAllPersonsAdapter,
)
from backend.infrastructure.repositories_impl.extractor_data_show_profile import (
    ExtractorDataShowProfile,
)
from backend.infrastructure.repositories_impl.extractor_data_uodate import (
    ExtractorDataUpdateImpl,
)
from backend.infrastructure.repositories_impl.extraer_data_login import (
    ExtraerDataLoginAdapter,
)
from backend.infrastructure.repositories_impl.hasher import HasherAdapter
from backend.infrastructure.repositories_impl.password_comparator import (
    PasswordComparator,
)
from backend.infrastructure.repositories_impl.person_repository import (
    PostgresPersonRepository,
)
from backend.infrastructure.repositories_impl.validator_login import (
    PersonLoginValidator,
)
from backend.infrastructure.repositories_impl.validator_person import (
    PersonRegisterValidator,
)
from backend.infrastructure.repositories_impl.validator_update_profile import (
    ValidatorUpdateProfile,
)


@dataclass(frozen=True, slots=True)
class ActorContext:
    """Contexto de actor autenticado para casos de uso de autorización."""

    person: Person
    rol: Rols
    username: str


def check_database_health() -> dict[str, str]:
    """Verifica conectividad real a la base de datos."""
    try:
        conn: Any = connection
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        raise DatabaseError(f"Base de datos no disponible: {exc}") from exc


def get_jwt_service() -> JWTService:
    return JWTService()


def get_register_person_use_case() -> RegisterPersonUseCase:
    existing_persons = [
        PersonMapper.to_domain(row) for row in PersonModel.objects.all()
    ]
    return RegisterPersonUseCase(
        register_repository=PostgresPersonRepository(),
        hasheo=HasherAdapter(),
        # pyrefly: ignore[bad-argument-type]
        validator_person=PersonRegisterValidator(existing_records=existing_persons),
    )


def get_login_person_use_case() -> LoginPersonUseCase:
    return LoginPersonUseCase(
        # pyrefly: ignore[bad-argument-type]
        extractor_data=ExtraerDataLoginAdapter(
            person_finder=lambda email: _find_domain_person_by_email(email)
        ),
        password_comparator=PasswordComparator(),
        # pyrefly: ignore[bad-argument-type]
        validator_person=PersonLoginValidator(),
    )


def get_show_profile_use_case() -> UseCaseShowProfile:
    return UseCaseShowProfile(
        ExtractorDataShowProfile(model=PersonModel),
    )


def get_update_profile_use_case() -> UpdateProfileUseCase:
    return UpdateProfileUseCase(
        # pyrefly: ignore[bad-argument-type]
        validator_input=ValidatorUpdateProfile(),
        extractor=ExtractorDataUpdateImpl(model=PersonModel),
        repository=PostgresPersonRepository(),
    )


def get_show_persons_use_case() -> UseCaseShowPersons:
    return UseCaseShowPersons(
        extractor_all_persons=ExtractorAllPersonsAdapter(),
    )


def get_detail_persons_use_case() -> UseCaseDetailPersons:
    return UseCaseDetailPersons(
        extractor_data_profile=ExtractorDataShowProfile(model=PersonModel),
    )


def get_update_persons_use_case() -> UseCaseUpdatePersons:
    return UseCaseUpdatePersons(
        repository=PostgresPersonRepository(),
        # pyrefly: ignore[bad-argument-type]
        validator_input=ValidatorUpdateProfile(),
        extractor=ExtractorDataUpdateImpl(model=PersonModel),
    )


def get_delete_persons_use_case() -> UseCaseDeletePersons:
    return UseCaseDeletePersons(
        repository=PostgresPersonRepository(),
        extractor=ExtractorDataShowProfile(model=PersonModel),
    )


def resolve_person_id_and_role(email: str) -> tuple[int, str | None]:
    """Obtiene el id numérico y rol de BD para emitir tokens JWT en login."""
    row = PersonModel.objects.filter(email=email.strip().lower()).first()
    if row is None:
        raise RepositoryImplError(f"Persona con email '{email}' no encontrada")
    role_link = (
        PersonRoleModel.objects.select_related("role").filter(person=row).first()
    )
    role_name = role_link.role.name if role_link is not None else None
    return int(row.id), role_name


def resolve_target_role(username: str) -> Rols:
    """Resuelve el Rols de dominio asignado a un usuario objetivo."""
    row = PersonModel.objects.filter(username=username).first()
    if row is None:
        return Rols.STUDENT
    role_link = (
        PersonRoleModel.objects.select_related("role").filter(person=row).first()
    )
    if role_link is not None and role_link.role.code in Rols.__members__:
        return Rols[role_link.role.code]
    return Rols.STUDENT


def resolve_actor_from_claims(claims: dict[str, Any]) -> ActorContext:
    """Reconstruye ActorContext desde los claims de un token JWT verificado."""
    user_id = claims.get("user_id") or claims.get("sub")
    row = None
    if user_id is not None and str(user_id).isdigit():
        row = PersonModel.objects.filter(pk=int(user_id)).first()
    if row is None and claims.get("username"):
        row = PersonModel.objects.filter(username=claims["username"]).first()
    if row is None:
        raise RepositoryImplError("Actor autenticado no existe en base de datos")

    person = PersonMapper.to_domain(row)
    role_link = (
        PersonRoleModel.objects.select_related("role").filter(person=row).first()
    )
    if role_link is not None and role_link.role.code in Rols.__members__:
        rol = Rols[role_link.role.code]
    else:
        claim_role = claims.get("role")
        rol = _parse_role(claim_role)

    return ActorContext(person=person, rol=rol, username=person.username)


def _find_domain_person_by_email(email: str) -> Person | None:
    row = PersonModel.objects.filter(email=email.strip().lower()).first()
    if row is None:
        return None
    return PersonMapper.to_domain(row)


def _parse_role(raw_role: Any) -> Rols:
    if isinstance(raw_role, str):
        for rol in Rols:
            if rol.value == raw_role or rol.name == raw_role:
                return rol
    return Rols.STUDENT
