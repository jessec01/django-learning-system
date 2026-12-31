import math
import random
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
from backend.application.person.error import (
    InterfaceIHasherError,
    InterfaceIValidateError,
)
from backend.application.person.use_cases.register_person import RegisterPersonUseCase
from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import DomainError, PersonException
from backend.infrastructure.repositories_impl.validator_person import (
    PersonRegisterValidator,
)


def poisson_sample(rng: random.Random, lam: float) -> int:
    """Generador de Knuth para distribución de Poisson(lambda) con semilla fija."""
    limit = math.exp(-lam)
    k = 0
    p = 1.0
    while p > limit:
        k += 1
        p *= rng.random()
    return k - 1


class AdversarialFakeRepo:
    def __init__(self) -> None:
        self.records: list[Person] = []

    def create_person(self, person: Person) -> Person:
        if not isinstance(person, Person):
            raise TypeError(
                f"Contrato roto: create_person recibió {type(person).__name__} en vez de Person."
            )
        self.records.append(person)
        return person

    def update_person(self, person: Person) -> Person:
        return person

    def delete_person(self, person: Person) -> Person:
        return person


class AdversarialFakeHasheo:
    def validate_password(self, password: str) -> bool:
        return isinstance(password, str) and len(password.strip()) >= 6

    def hash_password(self, password: str) -> str:
        return f"argon2_fake::{password}"


class AdversarialFakeValidator:
    def __init__(self, repo: AdversarialFakeRepo) -> None:
        self.repo = repo

    def validate_value(self, value: dict) -> bool:
        return isinstance(value, dict) and all(
            isinstance(v, str) and v.strip() for v in value.values()
        )

    def validate_unique_username(self, username: str) -> bool:
        if any(p.username == username for p in self.repo.records):
            raise PersonException(f"Username duplicado: {username}")
        return True

    def validate_unique_email(self, email: str) -> bool:
        if any(p.email == email for p in self.repo.records):
            raise PersonException(f"Email duplicado: {email}")
        return True


class TestAdversarialRegisterPoisson(unittest.TestCase):
    """
    Simula tráfico caótico de registro desde Presentation/Frontend usando
    ráfagas con distribución de Poisson (semilla fija = 42) mezclando
    usuarios válidos, duplicados, payloads maliciosos y tipos corruptos.
    """

    def test_poisson_burst_registration_chaos_preserves_domain_and_output_integrity(
        self,
    ):
        rng = random.Random(42)
        repo = AdversarialFakeRepo()
        uc = RegisterPersonUseCase(
            register_repository=repo,
            hasheo=AdversarialFakeHasheo(),
            # pyrefly: ignore[bad-argument-type]
            validator_person=PersonRegisterValidator(existing_records=repo.records),
        )

        valid_counter = 0
        total_attempts = 0
        poison_templates = [
            lambda i: DTOInputRegisterPerson(
                "", "Perozo", f"bad_{i}", f"b{i}@ex.com", "Secret123!", "+584241234567"
            ),
            lambda i: DTOInputRegisterPerson(
                "   ",
                "Perozo",
                f"ws_{i}",
                f"w{i}@ex.com",
                "Secret123!",
                "+584241234567",
            ),
            lambda i: DTOInputRegisterPerson(
                "Jesse",
                "Castillo",
                f"short_{i}",
                f"s{i}@ex.com",
                "123",
                "+584241234567",
            ),
            lambda i: DTOInputRegisterPerson(
                "Jesse", "Castillo", f"badph_{i}", f"p{i}@ex.com", "Secret123!", "123"
            ),
            lambda i: DTOInputRegisterPerson(
                "<script>alert(1)</script>",
                "XSS",
                f"xss_{i}",
                f"x{i}@ex.com",
                "Secret123!",
                "+584241234567",
            ),
            lambda i: DTOInputRegisterPerson(
                "SQLi",
                "User",
                "'; DROP TABLE users;--",
                "dup@ex.com",
                "Secret123!",
                "+584241234567",
            ),
            lambda i: DTOInputRegisterPerson(
                # pyrefly: ignore[bad-argument-type]
                None,
                "Type",
                f"type_{i}",
                f"t{i}@ex.com",
                "Secret123!",
                "+584241234567",
            ),
        ]

        # 50 ráfagas con tamaño k ~ Poisson(lambda=4.5) (~225 intentos caóticos)
        for burst_idx in range(50):
            burst_size = max(1, poisson_sample(rng, lam=4.5))
            for req_idx in range(burst_size):
                total_attempts += 1
                roll = rng.random()

                if roll < 0.45:
                    # Registro válido único
                    valid_counter += 1
                    dto = DTOInputRegisterPerson(
                        first_name=f"User{valid_counter}",
                        last_name="Valid",
                        username=f"user_{valid_counter}",
                        email=f"user_{valid_counter}@example.com",
                        password="StrongPassword123",
                        phone="+584241234567",
                    )
                    out = uc.execute(dto)
                    self.assertIsInstance(out, DTOOutputRegisterPerson)
                    self.assertEqual(out.username, dto.username)
                    self.assertEqual(out.email, dto.email)
                    self.assertEqual(out.first_name, dto.first_name)
                    self.assertEqual(out.last_name, dto.last_name)
                elif roll < 0.65 and repo.records:
                    # Intento de duplicado contra un usuario ya registrado
                    victim = rng.choice(repo.records)
                    dup_dto = DTOInputRegisterPerson(
                        first_name="Clon",
                        last_name="Atacante",
                        username=victim.username,
                        email=victim.email,
                        password="StrongPassword123",
                        phone="+584241234567",
                    )
                    with self.assertRaises(
                        (DomainError, InterfaceIValidateError, InterfaceIHasherError)
                    ):
                        uc.execute(dup_dto)
                else:
                    # Payload venenoso desde frontend/presentación
                    poison_dto = rng.choice(poison_templates)(f"{burst_idx}_{req_idx}")
                    with self.assertRaises(
                        (DomainError, InterfaceIValidateError, InterfaceIHasherError)
                    ):
                        uc.execute(poison_dto)

        # Invariantes globales tras toda la tormenta Poisson
        self.assertGreater(total_attempts, 100)
        usernames = [p.username for p in repo.records]
        emails = [p.email for p in repo.records]
        self.assertEqual(
            len(usernames),
            len(set(usernames)),
            "Hay usernames duplicados en persistencia.",
        )
        self.assertEqual(
            len(emails), len(set(emails)), "Hay emails duplicados en persistencia."
        )
        for person in repo.records:
            self.assertIsInstance(person, Person)
            self.assertTrue(person.password.startswith("argon2_fake::"))
            self.assertNotIn("StrongPassword123", repr(person))
