import sqlite3
import sys
import unittest
from dataclasses import dataclass
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[3] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import (
    DomainError,
    EntityEmptyException,
    EntityException,
    PersonException,
    PersonHideException,
    PersonInactiveException,
    PersonVisibleException,
    ValueObjectException,
)
from backend.domain.value_objects.person import ValueObjectPerson


# ==============================================================================
# Capa ficticia de Aplicación (DTOs + Repositorio SQLite + Use Cases)
# Solo para validar la integración real: DTO -> ValueObject -> Entity -> SQLite
# ==============================================================================
@dataclass(frozen=True)
class RegisterPersonDTO:
    username: str
    first_name: str
    last_name: str
    email: str
    phone: str
    password: str


@dataclass(frozen=True)
class LoginPersonDTO:
    username: str
    password: str


@dataclass(frozen=True)
class UpdateProfileDTO:
    username: str
    first_name: str
    last_name: str
    email: str
    phone: str
    password: str


class SqlitePersonRepository:
    """Persistencia real ligera en SQLite en memoria (sin afectar rendimiento)."""

    def __init__(self) -> None:
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """
            CREATE TABLE persons (
                username TEXT PRIMARY KEY,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT NOT NULL,
                password TEXT NOT NULL,
                is_active INTEGER NOT NULL,
                is_visible INTEGER NOT NULL
            )
            """
        )
        self.conn.commit()

    def save(self, person: Person) -> None:
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO persons (username, first_name, last_name, email, phone, password, is_active, is_visible)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(username) DO UPDATE SET
                    first_name = excluded.first_name,
                    last_name = excluded.last_name,
                    email = excluded.email,
                    phone = excluded.phone,
                    password = excluded.password,
                    is_active = excluded.is_active,
                    is_visible = excluded.is_visible
                """,
                (
                    person.username,
                    person.first_name,
                    person.last_name,
                    person.email,
                    person.phone,
                    person.password,
                    int(person.is_active),
                    int(person.is_visible),
                ),
            )

    def get_by_username(self, username: str) -> Person | None:
        row = self.conn.execute(
            "SELECT * FROM persons WHERE username = ?", (username,)
        ).fetchone()
        if row is None:
            return None
        person = Person(
            username=row["username"],
            first_name=row["first_name"],
            last_name=row["last_name"],
            email=row["email"],
            phone=row["phone"],
            password=row["password"],
        )
        # Reconstruye el estado persistido respetando las transiciones de la entidad
        if not bool(row["is_active"]):
            person.desactive_person()
        elif not bool(row["is_visible"]):
            person.hide_profile()
        return person

    def close(self) -> None:
        self.conn.close()


class FictionPersonUseCases:
    """Orquestación de casos de uso conectando DTO -> ValueObject -> Person -> Repo."""

    def __init__(self, repo: SqlitePersonRepository) -> None:
        self.repo = repo

    def _build_vo_and_person(
        self, dto: RegisterPersonDTO | UpdateProfileDTO
    ) -> tuple[ValueObjectPerson, Person]:
        # 1. Validación de Value Object (dispara ValueObjectException si falla formato/rango)
        vo = ValueObjectPerson(
            username=dto.username,
            first_name=dto.first_name,
            last_name=dto.last_name,
            email=dto.email,
            phone=dto.phone,
            password=dto.password,
        )
        # 2. Construcción de Entidad (dispara EntityException si falla invariante de entidad)
        assert vo.first_name is not None
        assert vo.last_name is not None
        assert vo.email is not None
        assert vo.phone is not None
        assert vo.password is not None
        person = Person(
            username=dto.username,
            first_name=vo.first_name,
            last_name=vo.last_name,
            email=vo.email,
            phone=vo.phone,
            password=vo.password,
        )
        return vo, person

    def register_person(self, dto: RegisterPersonDTO) -> Person:
        if self.repo.get_by_username(dto.username) is not None:
            raise PersonException(f"El usuario '{dto.username}' ya existe.")
        _, person = self._build_vo_and_person(dto)
        self.repo.save(person)
        return person

    def login_person(self, dto: LoginPersonDTO) -> Person:
        person = self.repo.get_by_username(dto.username)
        if person is None:
            raise PersonException(f"Usuario '{dto.username}' no encontrado.")
        person.validate_active_entities_person()
        if person.password != dto.password:
            raise PersonException("Credenciales inválidas.")
        return person

    def create_person(self, actor: Person, dto: RegisterPersonDTO) -> Person:
        actor.validate_active_entities_person()
        return self.register_person(dto)

    def update_profile(
        self, actor: Person, target_username: str, dto: UpdateProfileDTO
    ) -> Person:
        actor.validate_active_entities_person()
        target = self.repo.get_by_username(target_username)
        if target is None:
            raise PersonException(f"Perfil '{target_username}' no encontrado.")

        # 1. Validar nuevos datos en ValueObject antes de mutar entidad/BD
        vo = ValueObjectPerson(
            username=dto.username,
            first_name=dto.first_name,
            last_name=dto.last_name,
            email=dto.email,
            phone=dto.phone,
            password=dto.password,
        )
        # 2. Validar estado y reglas de negocio de Person desde el Use Case y aplicar cambio
        target.validate_active_entities_person()
        target.validate_visible_entities_person()
        target.validate_update_person(
            username=dto.username,
            first_name=vo.first_name,
            last_name=vo.last_name,
            email=vo.email,
            phone=vo.phone,
        )
        self.repo.save(target)
        return target

    def search_person(self, actor: Person, username: str) -> Person | None:
        actor.validate_active_entities_person()
        return self.repo.get_by_username(username)

    def delete_person(self, actor: Person, target_username: str) -> Person:
        actor.validate_active_entities_person()
        target = self.repo.get_by_username(target_username)
        if target is None:
            raise PersonException(f"Persona '{target_username}' no encontrada.")
        target.hide_profile()
        self.repo.save(target)
        return target


# ==============================================================================
# Suite de Integración (Happy Path -> Mid Level -> Hard Level)
# ==============================================================================
class TestDomainUseCasesIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = SqlitePersonRepository()
        self.uc = FictionPersonUseCases(self.repo)
        self.base_dto = RegisterPersonDTO(
            username="gperozo",
            first_name="Gregory",
            last_name="Perozo",
            email="gregory@example.com",
            phone="+584241234567",
            password="SecretPassword123",
        )

    def tearDown(self) -> None:
        self.repo.close()

    # ------------------------------------------------------------------
    # Nivel 1: Happy Path (Flujo completo DTO -> VO -> Entity -> SQLite)
    # ------------------------------------------------------------------
    def test_happy_path_full_use_cases_orchestration_with_sqlite(self):
        """
        [Happy Path]
        Flujo completo: register -> login -> create_person (actor activo) ->
        search_person -> update_profile (propio y existente) -> delete_person.
        """
        self.uc.register_person(self.base_dto)
        logged = self.uc.login_person(
            LoginPersonDTO(username="gperozo", password="SecretPassword123")
        )
        self.assertTrue(logged.is_active)

        created = self.uc.create_person(
            logged,
            RegisterPersonDTO(
                username="jcastillo",
                first_name="Jesse",
                last_name="Castillo",
                email="jesse@example.com",
                phone="+584121234567",
                password="AnotherSecret123",
            ),
        )
        found = self.uc.search_person(logged, "jcastillo")
        assert found is not None
        self.assertEqual(found.first_name, created.first_name)

        # Update del perfil de la sesión ficticia y del perfil existente
        self.uc.update_profile(
            logged,
            "gperozo",
            UpdateProfileDTO(
                username="gperozo",
                first_name="Gregory",
                last_name="Perozo",
                email="new_greg@example.com",
                phone="+584249999999",
                password="NewPassword123",
            ),
        )
        self.uc.update_profile(
            logged,
            "jcastillo",
            UpdateProfileDTO(
                username="jcastillo",
                first_name="Jesse",
                last_name="Castillo",
                email="new_jesse@example.com",
                phone="+584129999999",
                password="NewPassword456",
            ),
        )
        updated_jesse = self.uc.search_person(logged, "jcastillo")
        assert updated_jesse is not None
        self.assertEqual(updated_jesse.email, "new_jesse@example.com")

        deleted = self.uc.delete_person(logged, "jcastillo")
        self.assertFalse(deleted.is_visible)
        persisted = self.uc.search_person(logged, "jcastillo")
        assert persisted is not None
        self.assertFalse(persisted.is_visible)

    # ------------------------------------------------------------------
    # Nivel 2: Mid Level (Trazabilidad exacta de capa en excepciones)
    # ------------------------------------------------------------------
    def test_mid_exception_traceability_value_object_vs_entity(self):
        """
        [Mid Level]
        Al fallar el flujo, la excepción debe identificar exactamente si el fallo
        ocurrió en el Value Object (ValueObjectException) o en la Entidad (EntityException/PersonException).
        """
        # Fallo de Value Object (teléfono != 13 chars) -> ValueObjectException, NO EntityException
        bad_vo_dto = RegisterPersonDTO(
            username="badvo",
            first_name="Jesse",
            last_name="Castillo",
            email="jesse@example.com",
            phone="123",
            password="SecretPassword123",
        )
        with self.assertRaises(ValueObjectException) as vo_ctx:
            self.uc.register_person(bad_vo_dto)
        self.assertNotIsInstance(vo_ctx.exception, EntityException)

        # Fallo de Entidad (construcción directa de Person con username vacío) -> EntityEmptyException, NO ValueObjectException
        with self.assertRaises(EntityEmptyException) as ent_ctx:
            Person(
                username="   ",
                first_name="Jesse",
                last_name="Castillo",
                email="jesse@example.com",
                phone="+584241234567",
                password="SecretPassword123",
            )
        self.assertNotIsInstance(ent_ctx.exception, ValueObjectException)

        # Fallo de regla de negocio en Entidad (sesión inactiva) -> PersonInactiveException
        actor = self.uc.register_person(self.base_dto)
        actor.desactive_person()
        with self.assertRaises(PersonInactiveException) as rule_ctx:
            self.uc.create_person(actor, self.base_dto)
        self.assertIsInstance(rule_ctx.exception, PersonException)
        self.assertNotIsInstance(rule_ctx.exception, ValueObjectException)

    # ------------------------------------------------------------------
    # Nivel 3: Hard Level (Invariantes, Atomicidad y Blindaje de Negocio)
    # ------------------------------------------------------------------
    def test_hard_inactive_actor_cannot_execute_any_use_case_and_no_db_corruption(self):
        """
        [Hard 1 — Sesión inactiva corta todo el flujo sin corromper SQLite]
        Basado en test_adversarial_person_elo y test_adversarial_business_rules:
        Si el actor está inactivo, no puede crear, buscar, actualizar ni borrar.
        """
        actor = self.uc.register_person(self.base_dto)
        actor.desactive_person()
        self.repo.save(actor)

        with self.assertRaises(PersonInactiveException):
            self.uc.login_person(LoginPersonDTO("gperozo", "SecretPassword123"))
        with self.assertRaises(PersonInactiveException):
            self.uc.create_person(
                actor,
                RegisterPersonDTO(
                    username="intruso",
                    first_name="Intruso",
                    last_name="Malicioso",
                    email="intruso@example.com",
                    phone="+584240000000",
                    password="SecretPassword123",
                ),
            )
        with self.assertRaises(PersonInactiveException):
            self.uc.search_person(actor, "gperozo")
        with self.assertRaises(PersonInactiveException):
            self.uc.update_profile(
                actor,
                "gperozo",
                UpdateProfileDTO(
                    "gperozo",
                    "Gregory",
                    "Perozo",
                    "hacked@example.com",
                    "+584241234567",
                    "SecretPassword123",
                ),
            )
        with self.assertRaises(PersonInactiveException):
            self.uc.delete_person(actor, "gperozo")

        self.assertIsNone(self.repo.get_by_username("intruso"))

    def test_hard_failed_update_does_not_corrupt_persisted_state(self):
        """
        [Hard 2 — Atomicidad ante fallo parcial en VO o Entidad]
        Si update_profile falla por datos inválidos en VO o por perfil oculto en Person,
        la base de datos SQLite debe conservar los datos originales intactos.
        """
        actor = self.uc.register_person(self.base_dto)

        # 1. Falla en VO (password muy corta) -> BD intacta
        with self.assertRaises(ValueObjectException):
            self.uc.update_profile(
                actor,
                "gperozo",
                UpdateProfileDTO(
                    "gperozo",
                    "Hacked",
                    "Perozo",
                    "hacked@example.com",
                    "+584241234567",
                    "123",
                ),
            )
        persisted = self.repo.get_by_username("gperozo")
        assert persisted is not None
        self.assertEqual(persisted.first_name, "Gregory")
        self.assertEqual(persisted.email, "gregory@example.com")

        # 2. Soft-delete -> doble delete falla con PersonHideException;
        #    update sobre perfil oculto falla con PersonVisibleException y BD intacta.
        self.uc.delete_person(actor, "gperozo")
        with self.assertRaises(PersonHideException):
            self.uc.delete_person(actor, "gperozo")
        with self.assertRaises(PersonVisibleException):
            self.uc.update_profile(
                actor,
                "gperozo",
                UpdateProfileDTO(
                    "gperozo",
                    "Otro",
                    "Perozo",
                    "otro@example.com",
                    "+584241234567",
                    "SecretPassword123",
                ),
            )
        persisted_after = self.repo.get_by_username("gperozo")
        assert persisted_after is not None
        self.assertEqual(persisted_after.first_name, "Gregory")
        self.assertFalse(persisted_after.is_visible)

    def test_hard_no_secret_leak_in_logs_or_domain_errors(self):
        """
        [Hard 3 — Seguridad: Sin fuga de contraseñas]
        Ni repr(person) ni str(person) ni las excepciones de dominio deben
        exponer la contraseña en texto plano.
        """
        person = self.uc.register_person(self.base_dto)
        self.assertNotIn("SecretPassword123", repr(person))
        self.assertNotIn("SecretPassword123", str(person))

        try:
            self.uc.login_person(LoginPersonDTO("gperozo", "WrongPassword123"))
        except DomainError as exc:
            self.assertNotIn("SecretPassword123", str(exc))
            self.assertNotIn("WrongPassword123", str(exc))
