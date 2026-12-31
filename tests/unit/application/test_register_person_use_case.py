import sys
import unittest
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[3] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.application.person.dtos import (
    DTOInputRegisterPerson,
    DTOOutputRegisterPerson,
)
from backend.application.person.use_cases.register_person import RegisterPersonUseCase
from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import DomainError, PersonException


class FakePersonRepository:
    def __init__(self) -> None:
        self._storage: dict[str, Person] = {}

    def get_by_username(self, username: str) -> Person | None:
        return self._storage.get(username)

    def create_person(self, person: Person) -> Person:
        if not isinstance(person, Person):
            raise TypeError(f"Se esperaba Person, se recibió {type(person).__name__}.")
        self._storage[person.username] = person
        return person

    def update_person(self, person: Person) -> Person:
        self._storage[person.username] = person
        return person

    def delete_person(self, person: Person) -> Person:
        self._storage.pop(person.username, None)
        return person


class FakeHasheo:
    def validate_password(self, password: str) -> bool:
        return isinstance(password, str) and len(password.strip()) >= 6

    def hash_password(self, password: str) -> str:
        return f"hashed::{password}"


class FakeValidator:
    def __init__(self, repo: FakePersonRepository) -> None:
        self.repo = repo

    def validate_value(self, value):
        return value

    def validate_unique_username(self, username: str) -> bool:
        if self.repo.get_by_username(username) is not None:
            raise PersonException(f"Username '{username}' duplicado.")
        return True

    def validate_unique_email(self, email: str) -> bool:
        if any(p.email == email for p in self.repo._storage.values()):
            raise PersonException(f"Email '{email}' duplicado.")
        return True


class TestRegisterPersonUseCaseUseCase(unittest.TestCase):
    def test_register_person_creates_and_persists_valid_person(self):
        """[Happy Path Real] DTOInputRegisterPerson -> ValueObject/Person -> repo -> DTOOutputRegisterPerson."""
        repo = FakePersonRepository()
        use_case = RegisterPersonUseCase(
            register_repository=repo,
            hasheo=FakeHasheo(),
            # pyrefly: ignore[bad-argument-type]
            validator_person=FakeValidator(repo),
        )

        dto = DTOInputRegisterPerson(
            first_name="Gregory",
            last_name="Perozo",
            username="gperozo",
            email="gregory@example.com",
            password="SecretPassword123",
            phone="+584241234567",
        )
        output = use_case.execute(dto)

        self.assertIsInstance(output, DTOOutputRegisterPerson)
        self.assertEqual(output.username, "gperozo")
        self.assertEqual(output.email, "gregory@example.com")
        self.assertEqual(output.first_name, "Gregory")
        self.assertEqual(output.last_name, "Perozo")

        saved = repo.get_by_username("gperozo")
        assert saved is not None
        self.assertIsInstance(saved, Person)
        self.assertTrue(saved.is_active)
        self.assertTrue(saved.is_visible)
        self.assertNotEqual(saved.password, "SecretPassword123")

    def test_register_person_rejects_duplicate_username(self):
        """No debe registrar un username ya existente en el repositorio."""
        repo = FakePersonRepository()
        use_case = RegisterPersonUseCase(
            register_repository=repo,
            hasheo=FakeHasheo(),
            # pyrefly: ignore[bad-argument-type]
            validator_person=FakeValidator(repo),
        )

        dto = DTOInputRegisterPerson(
            first_name="Gregory",
            last_name="Perozo",
            username="gperozo",
            email="gregory@example.com",
            password="SecretPassword123",
            phone="+584241234567",
        )
        use_case.execute(dto)

        with self.assertRaises((PersonException, DomainError)):
            use_case.execute(
                DTOInputRegisterPerson(
                    first_name="Otro",
                    last_name="Usuario",
                    username="gperozo",
                    email="otro@example.com",
                    password="OtroPassword123",
                    phone="+584120000000",
                )
            )
