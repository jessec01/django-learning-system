import sys
import unittest
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[3] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.application.person.dtos import DtoOutputShowProfile
from backend.application.person.error import InterfaceIExtractorDataError
from backend.application.person.use_cases.show_profile import UseCaseShowProfile
from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import (
    PersonInactiveException,
    PersonVisibleException,
)
from backend.infrastructure.repositories_impl.extractor_data_show_profile import (
    ExtractorDataShowProfile,
)


class _Actor:
    def __init__(self, username: str) -> None:
        self.username = username


class TestShowProfile(unittest.TestCase):
    def _make_person(self) -> Person:
        return Person(
            username="jcastillo",
            first_name="Jesse",
            last_name="Castillo",
            email="jesse@example.com",
            phone="+584241234567",
            password="$2b$12$hashed_secret_do_not_leak_0000000000000000000000",
        )

    def test_show_profile_happy_path_excludes_password(self):
        """[Happy Path] Perfil activo y visible retorna DtoOutputShowProfile sin password."""
        person = self._make_person()
        uc = UseCaseShowProfile(ExtractorDataShowProfile(records=[person]))

        out = uc.execute(_Actor("jcastillo"))

        self.assertIsInstance(out, DtoOutputShowProfile)
        self.assertEqual(out.first_name, "Jesse")
        self.assertEqual(out.last_name, "Castillo")
        self.assertEqual(out.email, "jesse@example.com")
        self.assertEqual(out.phone, "+584241234567")
        self.assertFalse(hasattr(out, "password"))
        self.assertNotIn(person.password, repr(out))

    def test_show_profile_rejects_missing_person(self):
        """Si la persona no existe en repositorio, lanza InterfaceIExtractorDataError."""
        uc = UseCaseShowProfile(ExtractorDataShowProfile(records=[]))
        with self.assertRaises(InterfaceIExtractorDataError):
            uc.execute(_Actor("no_existe"))

    def test_show_profile_rejects_inactive_person(self):
        """Si la persona está inactiva, lanza PersonInactiveException."""
        person = self._make_person()
        person.desactive_person()
        uc = UseCaseShowProfile(ExtractorDataShowProfile(records=[person]))
        with self.assertRaises(PersonInactiveException):
            uc.execute(_Actor("jcastillo"))

    def test_show_profile_rejects_hidden_profile(self):
        """Si el perfil está oculto, lanza PersonVisibleException."""
        person = self._make_person()
        person.hide_profile()
        uc = UseCaseShowProfile(ExtractorDataShowProfile(records=[person]))
        with self.assertRaises(PersonVisibleException):
            uc.execute(_Actor("jcastillo"))
