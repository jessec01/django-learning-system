import sys
import unittest
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[3] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.domain.domainservice.authorize import AuthorizeDomainService
from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import DomainError
from backend.domain.service.roles import (
    Actions,
    LevelPrivilege,
    ResourcePermissions,
    Rols,
)


class TestAuthorizeAndRolesProblems(unittest.TestCase):
    def _make_person(self, username: str = "owner_1") -> Person:
        return Person(
            username=username,
            first_name="Jesse",
            last_name="Castillo",
            email=f"{username}@example.com",
            phone="+584241234567",
            password="hashed_secret_value",
        )

    def test_p1_base_permissions_owner_and_superadmin_work(self):
        """[Base actual] OWNER tiene CRUD, SUPERADMIN solo READ, otros roles bloqueados."""
        auth = AuthorizeDomainService()
        actor = self._make_person("owner")

        for action in (Actions.CREATE, Actions.UPDATE, Actions.DELETE, Actions.READ):
            self.assertTrue(
                auth.authorize(actor, Rols.OWNER, ResourcePermissions.PERSON, action)
            )

        self.assertTrue(
            auth.authorize(actor, Rols.SUPERADMIN, ResourcePermissions.PERSON, Actions.READ)
        )
        with self.assertRaises(DomainError):
            auth.authorize(actor, Rols.SUPERADMIN, ResourcePermissions.PERSON, Actions.DELETE)
        with self.assertRaises(DomainError):
            auth.authorize(actor, Rols.STUDENT, ResourcePermissions.PERSON, Actions.READ)

    def test_p2_hierarchy_levels_ordered_from_owner_zero_downwards(self):
        """[Problema 2] Verifica orden de niveles (0=OWNER es el mayor rango)."""
        self.assertEqual(LevelPrivilege.OWNER.value, 0)
        self.assertLess(LevelPrivilege.OWNER.value, LevelPrivilege.SUPERADMIN.value)
        self.assertLess(LevelPrivilege.SUPERADMIN.value, LevelPrivilege.ADMIN.value)
        self.assertLess(LevelPrivilege.ADMIN.value, LevelPrivilege.TEACHER.value)
        self.assertLess(LevelPrivilege.TEACHER.value, LevelPrivilege.STUDENT.value)

    def test_p3_inactive_owner_must_not_be_authorized_regardless_of_role(self):
        """[Problema 3] Un OWNER inactivo NO debe poder ejecutar acciones aunque tenga rol 0."""
        auth = AuthorizeDomainService()
        inactive_owner = self._make_person("owner_inactivo")
        inactive_owner.desactive_person()

        with self.assertRaises(DomainError):
            auth.authorize(
                inactive_owner,
                Rols.OWNER,
                ResourcePermissions.PERSON,
                Actions.READ,
            )

    def test_p4_disable_sets_inactive_and_detail_requires_visible_state(self):
        """[Problema 4] Borrar (inhabilitar) apaga is_active; detallar exige is_visible."""
        person = self._make_person("target_1")
        person.hide_profile()
        with self.assertRaises(DomainError):
            person.validate_visible_entities_person()

        person.desactive_person()
        self.assertFalse(person.is_active)
        self.assertFalse(person.is_visible)

    def test_p5_privilege_validation_contract_on_domain_service(self):
        """[Problema 5] Verifica privilege_validation en AuthorizeDomainService."""
        auth = AuthorizeDomainService()
        owner = self._make_person("owner_p5")
        self.assertTrue(
            auth.privilege_validation(
                owner, Rols.OWNER, ResourcePermissions.PERSON, Actions.DELETE
            )
        )
        with self.assertRaises(DomainError):
            auth.privilege_validation(
                owner, Rols.SUPERADMIN, ResourcePermissions.PERSON, Actions.DELETE
            )
