import random
import sys
import unittest
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[3] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.application.person.dtos import DTOInputLoginPerson, DTOOutputLoginPerson
from backend.application.person.error.identity_error import (
    InterfaceIPasswordComparatorError,
    InterfaceIValidatePersonLogin,
)
from backend.application.person.use_cases.login import LoginPersonUseCase
from backend.domain.entities.person import Person
from backend.infrastructure.repositories_impl.extraer_data_login import (
    ExtraerDataLoginAdapter,
)
from backend.infrastructure.repositories_impl.hasher import HasherAdapter
from backend.infrastructure.repositories_impl.password_comparator import (
    PasswordComparator,
)
from backend.infrastructure.repositories_impl.validator_login import (
    PersonLoginValidator,
)


class TestAdversarialLoginUniform(unittest.TestCase):
    """
    Simula tráfico caótico de login con distribución uniforme (semilla fija = 1337)
    mezclando logins válidos (con variaciones de casing/espacios) y ataques Red Team
    básicos intentando saltarse validadores, comparador de hash y tipado.
    """

    def test_uniform_login_chaos_and_red_team_bypass_attempts(self):
        rng = random.Random(1337)
        hasher = HasherAdapter()

        users_specs = [
            ("gperozo", "Gregory", "Perozo", "gregory@example.com", "GregPass123!"),
            ("jcastillo", "Jesse", "Castillo", "jesse@example.com", "JessePass456!"),
            ("mrodriguez", "Maria", "Rodriguez", "maria@example.com", "MariaPass789!"),
        ]
        records: list[Person] = []
        credentials: list[tuple[str, str, str]] = []
        for username, first_name, last_name, email, raw_pw in users_specs:
            hashed = hasher.hash_password(raw_pw)
            records.append(
                Person(
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    email=email,
                    phone="+584241234567",
                    password=hashed,
                )
            )
            credentials.append((email, username, raw_pw))

        uc = LoginPersonUseCase(
            # pyrefly: ignore[bad-argument-type]
            extractor_data=ExtraerDataLoginAdapter(records=records),
            password_comparator=PasswordComparator(),
            # pyrefly: ignore[bad-argument-type]
            validator_person=PersonLoginValidator(),
        )

        # Vectores Red Team básicos intentando evadir validación o autenticación
        red_team_payloads = [
            # SQLi / XSS en email
            DTOInputLoginPerson("' OR '1'='1", "GregPass123!"),
            DTOInputLoginPerson("gregory@example.com' OR 1=1--", "anything"),
            DTOInputLoginPerson("<script>alert(1)</script>@example.com", "GregPass123!"),
            DTOInputLoginPerson("admin'--@example.com", "GregPass123!"),
            # Null byte / caracteres de control en password
            DTOInputLoginPerson("gregory@example.com", "GregPass123!\x00"),
            DTOInputLoginPerson("gregory@example.com", "pass\nword"),
            DTOInputLoginPerson("gregory@example.com", "pass\rword"),
            # Password vacío o solo espacios
            DTOInputLoginPerson("gregory@example.com", ""),
            DTOInputLoginPerson("gregory@example.com", "     "),
            # DoS por longitud excesiva (>128 chars)
            DTOInputLoginPerson("gregory@example.com", "A" * 129),
            DTOInputLoginPerson("a" * 45 + "@example.com", "GregPass123!"),
            # Confusión de tipos
            DTOInputLoginPerson(None, "GregPass123!"),  # type: ignore[arg-type]
            DTOInputLoginPerson("gregory@example.com", None),  # type: ignore[arg-type]
            DTOInputLoginPerson(12345, "GregPass123!"),  # type: ignore[arg-type]
            # Ataque de "pass-the-hash": enviar el hash almacenado como password en texto plano
            DTOInputLoginPerson("gregory@example.com", records[0].password),
            # Email inexistente válido sintácticamente
            DTOInputLoginPerson("attacker@example.com", "GregPass123!"),
            # Contraseña incorrecta corta (no dañina, debe fallar en comparador)
            DTOInputLoginPerson("gregory@example.com", "123"),
        ]

        valid_successes = 0
        blocked_attacks = 0

        for _ in range(180):
            u = rng.uniform(0.0, 1.0)

            if u < 0.30:
                email, expected_username, raw_pw = rng.choice(credentials)
                variant_email = rng.choice(
                    [email, email.upper(), f"  {email}  ", f" {email.capitalize()} "]
                )
                out = uc.execute(DTOInputLoginPerson(email=variant_email, password=raw_pw))
                self.assertIsInstance(out, DTOOutputLoginPerson)
                self.assertEqual(out.email, email)
                self.assertEqual(out.username, expected_username)
                self.assertNotIn(raw_pw, repr(out))
                for rec in records:
                    self.assertNotIn(rec.password, repr(out))
                valid_successes += 1
            elif u < 0.55:
                # Contraseña incorrecta para usuario real
                email, _, _ = rng.choice(credentials)
                wrong_pw = f"Wrong_{rng.randint(1000, 9999)}!"
                with self.assertRaises(InterfaceIPasswordComparatorError) as ctx:
                    uc.execute(DTOInputLoginPerson(email=email, password=wrong_pw))
                for rec in records:
                    self.assertNotIn(rec.password, str(ctx.exception))
                blocked_attacks += 1
            else:
                # Vector Red Team uniforme
                attack_dto = rng.choice(red_team_payloads)
                with self.assertRaises(
                    (InterfaceIValidatePersonLogin, InterfaceIPasswordComparatorError)
                ) as ctx:
                    uc.execute(attack_dto)
                for rec in records:
                    self.assertNotIn(rec.password, str(ctx.exception))
                blocked_attacks += 1

        self.assertGreater(valid_successes, 20)
        self.assertGreater(blocked_attacks, 80)
