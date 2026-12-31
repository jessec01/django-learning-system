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


class TestHappyPathLogin(unittest.TestCase):
    def setUp(self) -> None:
        self.hasher = HasherAdapter()
        self.raw_password = "StrongPassword123!"
        self.hashed_password = self.hasher.hash_password(self.raw_password)
        self.user = Person(
            username="jcastillo",
            first_name="Jesse",
            last_name="Castillo",
            email="jesse@example.com",
            phone="+584241234567",
            password=self.hashed_password,
        )
        self.uc = LoginPersonUseCase(
            # pyrefly: ignore[bad-argument-type]
            extractor_data=ExtraerDataLoginAdapter(records=[self.user]),
            password_comparator=PasswordComparator(),
            # pyrefly: ignore[bad-argument-type]
            validator_person=PersonLoginValidator(),
        )

    def test_login_success_returns_output_dto_without_secrets(self):
        out = self.uc.execute(
            DTOInputLoginPerson(
                email="jesse@example.com",
                password=self.raw_password,
            )
        )
        self.assertIsInstance(out, DTOOutputLoginPerson)
        self.assertEqual(out.email, "jesse@example.com")
        self.assertEqual(out.username, "jcastillo")
        self.assertNotIn(self.raw_password, repr(out))
        self.assertNotIn(self.hashed_password, repr(out))

    def test_login_normalizes_email_whitespace_and_casing(self):
        out = self.uc.execute(
            DTOInputLoginPerson(
                email="   JESSE@Example.COM  ",
                password=self.raw_password,
            )
        )
        self.assertEqual(out.email, "jesse@example.com")
        self.assertEqual(out.username, "jcastillo")

    def test_login_rejects_nonexistent_email(self):
        with self.assertRaises(InterfaceIValidatePersonLogin):
            self.uc.execute(
                DTOInputLoginPerson(
                    email="missing@example.com",
                    password=self.raw_password,
                )
            )

    def test_login_rejects_wrong_password(self):
        with self.assertRaises(InterfaceIPasswordComparatorError):
            self.uc.execute(
                DTOInputLoginPerson(
                    email="jesse@example.com",
                    password="WrongPassword999!",
                )
            )
