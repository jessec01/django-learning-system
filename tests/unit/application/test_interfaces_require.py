import inspect
import sys
import unittest
from pathlib import Path
from typing import Protocol

SRC_DIR = str(Path(__file__).resolve().parents[3] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.application.person.dtos import (
    DTOInputRegisterPerson,
    DTOOutputRegisterPerson,
)
from backend.application.person.interfaces import IHasher, IValidatePersonRegister
from backend.application.person.use_cases.register_person import RegisterPersonUseCase
from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import DomainError, PersonException
from backend.domain.repositories import IPersonRepository


class StrictFakePersonRepo:
    """Repositorio fake estricto: exige recibir una entidad Person real."""

    def __init__(self) -> None:
        self.created: list[Person] = []
        self.should_fail: bool = False

    def create_person(self, person: Person) -> Person:
        if not isinstance(person, Person):
            raise TypeError(
                f"IPersonRepository.create_person() esperaba Person, recibió {type(person).__name__}."
            )
        if self.should_fail:
            raise RuntimeError("Fallo simulado en puerto de persistencia")
        self.created.append(person)
        return person

    def update_person(self, person: Person) -> Person:
        return person

    def delete_person(self, person: Person) -> Person:
        return person


class FakeHasheo:
    def __init__(self) -> None:
        self.hashed_inputs: list[str] = []

    def validate_password(self, password: str) -> bool:
        return isinstance(password, str) and len(password.strip()) >= 6

    def hash_password(self, password: str) -> str:
        self.hashed_inputs.append(password)
        return f"hashed::{password}"


class FakeValidatePersonRegister:
    def __init__(self, repo: StrictFakePersonRepo) -> None:
        self.repo = repo
        self.validated_calls: int = 0

    def validate_value(self, value):
        self.validated_calls += 1
        return value

    def validate_unique_username(self, username: str) -> bool:
        if any(p.username == username for p in self.repo.created):
            raise PersonException(f"Username '{username}' ya existe.")
        return True

    def validate_unique_email(self, email: str) -> bool:
        if any(p.email == email for p in self.repo.created):
            raise PersonException(f"Email '{email}' ya existe.")
        return True


class TestInterfacesRequire(unittest.TestCase):
    def test_required_ports_contracts_exist_and_are_protocols(self):
        """
        [Requerimiento 1] Valida que IPersonRepository, IHasher y IValidatePersonRegister
        sean Protocol reales y tengan sus métodos esperados.
        """
        for proto in (IPersonRepository, IHasher, IValidatePersonRegister):
            self.assertTrue(
                issubclass(proto, Protocol) or getattr(proto, "_is_protocol", False),
                msg=f"{proto.__name__} debe ser un Protocol.",
            )

        self.assertTrue(hasattr(IPersonRepository, "create_person"))
        self.assertTrue(hasattr(IHasher, "validate_password"))
        self.assertTrue(hasattr(IHasher, "hash_password"))
        self.assertTrue(hasattr(IValidatePersonRegister, "validate_value"))
        self.assertTrue(hasattr(IValidatePersonRegister, "validate_unique_username"))
        self.assertTrue(hasattr(IValidatePersonRegister, "validate_unique_email"))

    def test_absurd_use_case_cannot_work_without_injected_ports(self):
        """
        [Negación / Reductio ad Absurdum]
        RegisterPersonUseCase no puede instanciarse sin los 3 puertos obligatorios
        (register_repository, hasheo, validator_person).
        """
        sig = inspect.signature(RegisterPersonUseCase.__init__)
        params = [p for name, p in sig.parameters.items() if name != "self"]
        self.assertGreaterEqual(
            len(params),
            3,
            msg="RegisterPersonUseCase.__init__ debe recibir 3 puertos (repo, hasheo, validator).",
        )
        with self.assertRaises(TypeError):
            RegisterPersonUseCase()  # type: ignore[call-arg]

    def test_register_person_orchestrates_ports_entity_and_output_dto_correctly(self):
        """
        [Validación Real — Sin Trampa]
        RegisterPersonUseCase debe:
        1. Validar con validator_person.
        2. Hashear password con hasheo.hash_password() (nunca guardar texto plano).
        3. Construir y enviar una instancia real de Person (NO DTOInputRegisterPerson) al repo.
        4. Retornar DTOOutputRegisterPerson con cada campo en su atributo correcto.
        """
        repo = StrictFakePersonRepo()
        hasheo = FakeHasheo()
        validator = FakeValidatePersonRegister(repo)

        dto = DTOInputRegisterPerson(
            first_name="Gregory",
            last_name="Perozo",
            username="gperozo",
            email="gregory@example.com",
            password="SecretPassword123",
            phone="+584241234567",
        )
        uc = RegisterPersonUseCase(
            register_repository=repo,
            hasheo=hasheo,
            # pyrefly: ignore[bad-argument-type]
            validator_person=validator,
        )
        output = uc.execute(dto)

        self.assertIsInstance(output, DTOOutputRegisterPerson)
        self.assertEqual(output.username, "gperozo")
        self.assertEqual(output.email, "gregory@example.com")
        self.assertEqual(output.first_name, "Gregory")
        self.assertEqual(output.last_name, "Perozo")
        self.assertEqual(hasheo.hashed_inputs, ["SecretPassword123"])
        self.assertEqual(len(repo.created), 1)
        self.assertIsInstance(repo.created[0], Person)
        self.assertEqual(repo.created[0].password, "hashed::SecretPassword123")

    def test_absurd_duplicate_username_must_not_call_create_person(self):
        """
        [Negación ante duplicado]
        Si validate_unique_username lanza DomainError/PersonException, no se debe
        volver a persistir en create_person().
        """
        repo = StrictFakePersonRepo()
        hasheo = FakeHasheo()
        validator = FakeValidatePersonRegister(repo)
        uc = RegisterPersonUseCase(
            register_repository=repo,
            hasheo=hasheo,
            # pyrefly: ignore[bad-argument-type]
            validator_person=validator,
        )

        dto = DTOInputRegisterPerson(
            first_name="Gregory",
            last_name="Perozo",
            username="gperozo",
            email="gregory@example.com",
            password="SecretPassword123",
            phone="+584241234567",
        )
        uc.execute(dto)

        with self.assertRaises((PersonException, DomainError)):
            uc.execute(dto)

        self.assertEqual(len(repo.created), 1)
