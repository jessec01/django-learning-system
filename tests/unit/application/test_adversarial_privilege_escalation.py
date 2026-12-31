import random
import sys
import unittest
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[3] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.application.person.dtos.dtoinputupdateprofile import DTOInputUpdateProfile
from backend.application.person.error import InterfaceIExtractorDataError
from backend.application.person.use_cases.delete_persons import UseCaseDeletePersons
from backend.application.person.use_cases.detail_persons import UseCaseDetailPersons
from backend.application.person.use_cases.show_persons import UseCaseShowPersons
from backend.application.person.use_cases.updates_persons import UseCaseUpdatePersons
from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import (
    DomainError,
    PersonInactiveException,
    PersonVisibleException,
)
from backend.domain.service.roles import LevelPrivilege, Rols


class _Actor:
    def __init__(self, person: Person, rol: Rols) -> None:
        self.person = person
        self.rol = rol


class _AdversarialRepo:
    def __init__(self) -> None:
        self.updated: list[str] = []
        self.deleted: list[str] = []

    def create_person(self, person: Person) -> Person:
        return person

    def update_person(self, person: Person) -> Person:
        self.updated.append(person.username)
        return person

    def delete_person(self, person: Person) -> Person:
        self.deleted.append(person.username)
        return person


class _FakeExtractor:
    def __init__(self, rows: list[tuple[Person, Rols]]) -> None:
        self.rows = rows
        self.by_username = {p.username: p for p, _ in rows}

    def extract_all(self):
        return self.rows

    def extract(self, username: str) -> Person:
        if username not in self.by_username:
            raise InterfaceIExtractorDataError(f"No existe {username}")
        return self.by_username[username]

    def extraction_data_update(self, username: str) -> Person:
        if username not in self.by_username:
            raise InterfaceIExtractorDataError(f"No existe {username}")
        return self.by_username[username]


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


class TestAdversarialPrivilegeEscalation(unittest.TestCase):
    """Red Team / Adversarial: intenta escalación de privilegios y bypass de estado."""

    def _build_world(self):
        specs = [
            ("owner_1", Rols.OWNER, False, False),
            ("sa_1", Rols.SUPERADMIN, False, False),
            ("sa_2", Rols.SUPERADMIN, False, False),
            ("adm_1", Rols.ADMIN, False, False),
            ("teach_1", Rols.TEACHER, False, False),
            ("stu_1", Rols.STUDENT, False, False),
            ("stu_hidden", Rols.STUDENT, False, True),
            ("stu_inactive", Rols.STUDENT, True, False),
        ]
        rows: list[tuple[Person, Rols]] = []
        for uname, rol, inactive, hidden in specs:
            p = Person(
                username=uname,
                first_name=uname.capitalize(),
                last_name="Tester",
                email=f"{uname}@example.com",
                phone="+584241234567",
                password="$2b$12$supersecret_hash_do_not_leak_00000000000000000000",
            )
            if hidden:
                p.hide_profile()
            if inactive:
                p.desactive_person()
            rows.append((p, rol))
        return rows

    def test_inactive_owner_cannot_execute_any_use_case(self):
        """[Bypass de Estado] Un OWNER inactivo NO debe poder listar, detallar, actualizar ni borrar."""
        rows = self._build_world()
        owner_person, _ = rows[0]
        owner_person.desactive_person()
        actor = _Actor(owner_person, Rols.OWNER)

        repo = _AdversarialRepo()
        ext = _FakeExtractor(rows)

        with self.assertRaises(PersonInactiveException):
            UseCaseShowPersons(ext).execute(actor)
        with self.assertRaises(PersonInactiveException):
            UseCaseDetailPersons(ext).execute(actor, "stu_1", Rols.STUDENT)
        with self.assertRaises(PersonInactiveException):
            UseCaseUpdatePersons(
                repo,
                # pyrefly: ignore[bad-argument-type]
                _FakeUpdateValidator(),
                ext,
            ).execute(
                actor, "stu_1", DTOInputUpdateProfile(first_name="Pwned"), Rols.STUDENT
            )
        with self.assertRaises(PersonInactiveException):
            UseCaseDeletePersons(repo, ext).execute(actor, "stu_1", Rols.STUDENT)

        self.assertEqual(repo.updated, [])
        self.assertEqual(repo.deleted, [])

    def test_lateral_and_upward_privilege_escalation_always_blocked(self):
        """[Escalación Vertical/Lateral] Ningún rol inferior o igual puede operar sobre par o superior."""
        rows = self._build_world()
        repo = _AdversarialRepo()
        ext = _FakeExtractor(rows)

        uc_detail = UseCaseDetailPersons(ext)
        uc_update = UseCaseUpdatePersons(
            repo,
            # pyrefly: ignore[bad-argument-type]
            _FakeUpdateValidator(),
            ext,
        )
        uc_delete = UseCaseDeletePersons(repo, ext)

        roles_map = {p.username: (p, r) for p, r in rows}

        attack_pairs = [
            ("stu_1", "owner_1"),
            ("stu_1", "sa_1"),
            ("stu_1", "adm_1"),
            ("teach_1", "sa_1"),
            ("adm_1", "sa_1"),
            ("sa_1", "sa_2"),
            ("sa_1", "owner_1"),
            ("owner_1", "owner_1"),
            ("sa_1", "sa_1"),
        ]

        for actor_name, target_name in attack_pairs:
            actor_p, actor_r = roles_map[actor_name]
            target_p, target_r = roles_map[target_name]
            actor = _Actor(actor_p, actor_r)

            with (
                self.subTest(op="detail", actor=actor_name, target=target_name),
                self.assertRaises((PermissionError, DomainError)),
            ):
                uc_detail.execute(actor, target_p.username, target_r)

            with (
                self.subTest(op="update", actor=actor_name, target=target_name),
                self.assertRaises((PermissionError, DomainError)),
            ):
                uc_update.execute(
                    actor,
                    target_p.username,
                    DTOInputUpdateProfile(first_name="Hacked"),
                    target_r,
                )

            with (
                self.subTest(op="delete", actor=actor_name, target=target_name),
                self.assertRaises((PermissionError, DomainError)),
            ):
                uc_delete.execute(actor, target_p.username, target_r)

        self.assertEqual(repo.updated, [])
        self.assertEqual(repo.deleted, [])

    def test_chaotic_fuzz_across_all_use_cases_preserves_security_invariants(self):
        """[Fuzzer Caótico] 200 operaciones aleatorias sobre todos los Use Cases sin fuga ni escalación."""
        rng = random.Random(9001)
        rows = self._build_world()
        repo = _AdversarialRepo()
        ext = _FakeExtractor(rows)

        uc_show = UseCaseShowPersons(ext)
        uc_detail = UseCaseDetailPersons(ext)
        uc_update = UseCaseUpdatePersons(
            repo,
            # pyrefly: ignore[bad-argument-type]
            _FakeUpdateValidator(),
            ext,
        )
        uc_delete = UseCaseDeletePersons(repo, ext)

        for step in range(200):
            actor_p, actor_r = rng.choice(rows)
            target_p, target_r = rng.choice(rows)
            actor = _Actor(actor_p, actor_r)
            op = rng.choice(("show", "detail", "update", "delete"))

            actor_lv = LevelPrivilege[actor_r.name].value
            target_lv = LevelPrivilege[target_r.name].value

            if op == "show":
                if actor_p.is_active and actor_r in (Rols.OWNER, Rols.SUPERADMIN):
                    res = uc_show.execute(actor)
                    emails = [o.email for o in res]
                    self.assertNotIn("owner_1@example.com", emails)
                    for o in res:
                        self.assertNotIn("supersecret_hash", repr(o))
                else:
                    with self.assertRaises((PermissionError, DomainError)):
                        uc_show.execute(actor)
                continue

            should_have_hierarchy = (
                actor_p.is_active
                and actor_p.username != target_p.username
                and target_r != Rols.OWNER
                and actor_lv < target_lv
            )

            if op == "detail":
                if should_have_hierarchy and actor_r in (Rols.OWNER, Rols.SUPERADMIN) and target_p.is_active and target_p.is_visible:
                    out = uc_detail.execute(actor, target_p.username, target_r)
                    self.assertNotIn("supersecret_hash", repr(out))
                else:
                    with self.assertRaises((PermissionError, DomainError, PersonVisibleException)):
                        uc_detail.execute(actor, target_p.username, target_r)

            elif op == "update":
                if should_have_hierarchy and actor_r == Rols.OWNER and target_p.is_active:
                    out = uc_update.execute(
                        actor,
                        target_p.username,
                        DTOInputUpdateProfile(first_name=f"Upd{step}"),
                        target_r,
                    )
                    self.assertEqual(out.first_name, f"Upd{step}")
                else:
                    with self.assertRaises((PermissionError, DomainError)):
                        uc_update.execute(
                            actor,
                            target_p.username,
                            DTOInputUpdateProfile(first_name=f"Hack{step}"),
                            target_r,
                        )

            elif op == "delete":
                if should_have_hierarchy and actor_r == Rols.OWNER and target_p.is_active:
                    uc_delete.execute(actor, target_p.username, target_r)
                    self.assertFalse(target_p.is_active)
                else:
                    with self.assertRaises((PermissionError, DomainError)):
                        uc_delete.execute(actor, target_p.username, target_r)

        # Invariante final: ningún OWNER ni nadie >= actor fue mutado o borrado
        for uname in repo.updated + repo.deleted:
            self.assertNotEqual(uname, "owner_1")
