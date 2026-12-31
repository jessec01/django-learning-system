import sys
import unittest
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[3] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.application.person.dtos import DtoOutputShowProfile
from backend.application.person.dtos.dtoinputupdateprofile import DTOInputUpdateProfile
from backend.application.person.dtos.dtooutputupdateprofile import (
    DTOOutputUpdateProfile,
)
from backend.application.person.error import InterfaceIExtractorDataError
from backend.application.person.use_cases.delete_persons import UseCaseDeletePersons
from backend.application.person.use_cases.detail_persons import UseCaseDetailPersons
from backend.application.person.use_cases.show_persons import UseCaseShowPersons
from backend.application.person.use_cases.updates_persons import UseCaseUpdatePersons
from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import DomainError, PersonVisibleException
from backend.domain.service.roles import Rols


class _Actor:
    def __init__(self, person: Person, rol: Rols) -> None:
        self.person = person
        self.rol = rol


class _FakeAllExtractor:
    def __init__(self, rows: list[tuple[Person, Rols]]) -> None:
        self.rows = rows

    def extract_all(self):
        return self.rows


class _FakeDetailExtractor:
    def __init__(self, mapping: dict[str, Person]) -> None:
        self.mapping = mapping

    def extract(self, username: str) -> Person:
        if username not in self.mapping:
            raise InterfaceIExtractorDataError(f"No existe {username}")
        return self.mapping[username]

    def extraction_data_update(self, username: str) -> Person:
        return self.mapping[username]


class _FakeRepo:
    def __init__(self) -> None:
        self.updated: list[Person] = []
        self.deleted: list[Person] = []

    def create_person(self, person: Person) -> Person:
        return person

    def update_person(self, person: Person) -> Person:
        self.updated.append(person)
        return person

    def delete_person(self, person: Person) -> Person:
        self.deleted.append(person)
        return person


class _FakeUpdateValidator:
    def validate_update_person(
        self,
        username=None,
        first_name=None,
        last_name=None,
        email=None,
        phone=None,
    ) -> DTOInputUpdateProfile:
        return DTOInputUpdateProfile(
            username=username,
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
        )


class TestPersonsCrudAuthorize(unittest.TestCase):
    def _make_person(self, username: str, hidden: bool = False) -> Person:
        p = Person(
            username=username,
            first_name=username.capitalize(),
            last_name="User",
            email=f"{username}@example.com",
            phone="+584241234567",
            password="hashed_secret_value",
        )
        if hidden:
            p.hide_profile()
        return p

    def test_show_persons_excludes_owner_same_or_higher_roles_and_hidden(self):
        owner = self._make_person("owner1")
        sa = self._make_person("sa1")
        admin = self._make_person("adm1")
        student = self._make_person("stu1")
        hidden_stu = self._make_person("stu2", hidden=True)

        uc = UseCaseShowPersons(
            _FakeAllExtractor(
                [
                    (owner, Rols.OWNER),
                    (sa, Rols.SUPERADMIN),
                    (admin, Rols.ADMIN),
                    (student, Rols.STUDENT),
                    (hidden_stu, Rols.STUDENT),
                ]
            )
        )
        res = uc.execute(_Actor(sa, Rols.SUPERADMIN))
        self.assertEqual(
            [p.email for p in res], ["adm1@example.com", "stu1@example.com"]
        )
        for out in res:
            self.assertIsInstance(out, DtoOutputShowProfile)

    def test_detail_persons_allows_superadmin_to_view_visible_student(self):
        sa = self._make_person("sa1")
        stu = self._make_person("stu1")
        uc = UseCaseDetailPersons(_FakeDetailExtractor({"sa1": sa, "stu1": stu}))

        out = uc.execute(_Actor(sa, Rols.SUPERADMIN), "stu1", Rols.STUDENT)
        self.assertIsInstance(out, DtoOutputShowProfile)
        self.assertEqual(out.email, "stu1@example.com")

    def test_detail_persons_blocks_owner_and_equal_or_higher_roles(self):
        owner = self._make_person("owner1")
        sa = self._make_person("sa1")
        sa_other = self._make_person("sa2")
        uc = UseCaseDetailPersons(
            _FakeDetailExtractor({"owner1": owner, "sa1": sa, "sa2": sa_other})
        )

        with self.assertRaises(DomainError):
            uc.execute(_Actor(sa, Rols.SUPERADMIN), "owner1", Rols.OWNER)

        with self.assertRaises(DomainError):
            uc.execute(_Actor(sa, Rols.SUPERADMIN), "sa2", Rols.SUPERADMIN)

    def test_detail_persons_rejects_hidden_target(self):
        sa = self._make_person("sa1")
        hidden_stu = self._make_person("stu2", hidden=True)
        uc = UseCaseDetailPersons(_FakeDetailExtractor({"sa1": sa, "stu2": hidden_stu}))

        with self.assertRaises(PersonVisibleException):
            uc.execute(_Actor(sa, Rols.SUPERADMIN), "stu2", Rols.STUDENT)

    def test_update_persons_allows_owner_to_update_student(self):
        owner = self._make_person("owner1")
        stu = self._make_person("stu1")
        repo = _FakeRepo()
        uc = UseCaseUpdatePersons(
            repository=repo,
            # pyrefly: ignore[bad-argument-type]
            validator_input=_FakeUpdateValidator(),
            extractor=_FakeDetailExtractor({"owner1": owner, "stu1": stu}),
        )

        out = uc.execute(
            _Actor(owner, Rols.OWNER),
            "stu1",
            DTOInputUpdateProfile(first_name="NuevoNombre"),
            Rols.STUDENT,
        )
        self.assertIsInstance(out, DTOOutputUpdateProfile)
        self.assertEqual(stu.first_name, "NuevoNombre")
        self.assertEqual(repo.updated, [stu])

    def test_update_persons_blocks_self_update_and_insufficient_role(self):
        owner = self._make_person("owner1")
        sa = self._make_person("sa1")
        stu = self._make_person("stu1")
        repo = _FakeRepo()
        uc = UseCaseUpdatePersons(
            repository=repo,
            # pyrefly: ignore[bad-argument-type]
            validator_input=_FakeUpdateValidator(),
            extractor=_FakeDetailExtractor({"owner1": owner, "sa1": sa, "stu1": stu}),
        )

        with self.assertRaises(DomainError):
            uc.execute(
                _Actor(owner, Rols.OWNER),
                "owner1",
                DTOInputUpdateProfile(first_name="AutoEdit"),
                Rols.OWNER,
            )

        with self.assertRaises(DomainError):
            uc.execute(
                _Actor(sa, Rols.SUPERADMIN),
                "stu1",
                DTOInputUpdateProfile(first_name="SinPermiso"),
                Rols.STUDENT,
            )
        self.assertEqual(repo.updated, [])

    def test_delete_persons_allows_owner_to_disable_student(self):
        owner = self._make_person("owner1")
        stu = self._make_person("stu1")
        repo = _FakeRepo()
        uc = UseCaseDeletePersons(
            repository=repo,
            extractor=_FakeDetailExtractor({"owner1": owner, "stu1": stu}),
        )

        uc.execute(_Actor(owner, Rols.OWNER), "stu1", Rols.STUDENT)
        self.assertFalse(stu.is_active)
        self.assertFalse(stu.is_visible)
        self.assertEqual(repo.deleted, [stu])

    def test_delete_persons_blocks_self_delete_and_insufficient_role(self):
        owner = self._make_person("owner1")
        sa = self._make_person("sa1")
        stu = self._make_person("stu1")
        repo = _FakeRepo()
        uc = UseCaseDeletePersons(
            repository=repo,
            extractor=_FakeDetailExtractor({"owner1": owner, "sa1": sa, "stu1": stu}),
        )

        with self.assertRaises(DomainError):
            uc.execute(_Actor(owner, Rols.OWNER), "owner1", Rols.OWNER)

        with self.assertRaises(DomainError):
            uc.execute(_Actor(sa, Rols.SUPERADMIN), "stu1", Rols.STUDENT)
        self.assertEqual(repo.deleted, [])
