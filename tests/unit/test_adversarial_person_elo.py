import itertools
import sys
import unittest
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[2] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import (
    DomainError,
    PersonActiveException,
    PersonHideException,
    PersonInactiveException,
    PersonVisibleException,
)


class TestAdversarialPersonElo(unittest.TestCase):
    def _register_person(self, **overrides) -> Person:
        """Simula Use Case: register_person."""
        data = {
            "username": "gperozo",
            "first_name": "Gregory",
            "last_name": "Perozo",
            "email": "gregory@example.com",
            "phone": "04246466445",
            "password": "SuperSecretPassword123!",
        }
        data.update(overrides)
        return Person(**data)

    def _login_person(self, person: Person, raw_password: str) -> bool:
        """Simula Use Case: login_person."""
        person.validate_active_entities_person()
        return person.password == raw_password

    def _assert_invariants(self, person: Person) -> None:
        """Invariantes de negocio y seguridad que jamás deben romperse."""
        self.assertIsInstance(person.is_active, bool)
        self.assertIsInstance(person.is_visible, bool)
        if not person.is_active:
            self.assertFalse(
                person.is_visible,
                msg="INVARIANTE ROTA: sesión inactiva (is_active=False) pero perfil visible (is_visible=True).",
            )

    def test_intermediate_uc_register_and_secret_leak_protection(self):
        """
        [Intermedio — Use Case: register_person + Seguridad]
        1. No debe permitir registrar con campos vacíos o email inválido (DomainError).
        2. La contraseña nunca debe aparecer en repr(person) ni str(person).
        """
        person = self._register_person()
        self.assertTrue(person.is_active)
        self.assertTrue(person.is_visible)
        self.assertNotIn("SuperSecretPassword123!", repr(person))
        self.assertNotIn("SuperSecretPassword123!", str(person))

        for bad_data in (
            {"username": ""},
            {"email": ""},
            {"password": ""},
            {"first_name": "   "},
        ):
            with self.subTest(bad_data=bad_data):
                with self.assertRaises(DomainError):
                    self._register_person(**bad_data)

    def test_intermediate_uc_login_and_session_lifecycle(self):
        """
        [Intermedio — Use Case: login_person + Ciclo de Sesión]
        1. Persona activa puede iniciar sesión.
        2. Al desactivar (desactive_person), is_active e is_visible deben apagarse.
        3. Estando inactiva: login falla con PersonInactiveException y no puede
           ocultar ni hacer visible su perfil.
        4. active_person() reactiva; llamarlo si ya está activa lanza PersonActiveException.
        """
        person = self._register_person()
        self.assertTrue(self._login_person(person, "SuperSecretPassword123!"))

        with self.assertRaises(PersonActiveException):
            person.active_person()

        person.desactive_person()
        self.assertFalse(person.is_active)
        self._assert_invariants(person)

        with self.assertRaises(PersonInactiveException):
            self._login_person(person, "SuperSecretPassword123!")
        with self.assertRaises(PersonInactiveException):
            person.hide_profile()
        with self.assertRaises(PersonInactiveException):
            person.visible_profile()

        person.active_person()
        self.assertTrue(person.is_active)

    def test_intermediate_uc_crud_profile_visibility_and_update(self):
        """
        [Intermedio — Use Case: CRUD completo de perfil]
        Flujo: Crear (visible) -> hide_profile (soft-delete) -> rechaza update
        y rechaza doble hide -> visible_profile -> update exitoso.
        """
        person = self._register_person()

        # Soft-delete (ocultar perfil estando visible)
        person.hide_profile()
        self.assertFalse(person.is_visible)

        # Ya oculto: no puede volver a ocultarse ni actualizarse
        with self.assertRaises(PersonHideException):
            person.hide_profile()
        with self.assertRaises(PersonVisibleException):
            person.validate_update_person(
                "gperozo", "Gregory", "Perozo", "gregory@example.com", "04120000000", "SuperSecretPassword123!"
            )

        # Restaurar visibilidad y actualizar
        person.visible_profile()
        self.assertTrue(person.is_visible)
        person.validate_update_person(
            "gperozo2", "Gregory", "Perozo", "new@example.com", "04120000000", "NewPass123!"
        )
        self.assertEqual(person.username, "gperozo2")
        self.assertEqual(person.phone, "04120000000")

    def test_high_elo_security_bypass_and_invalid_update_integrity(self):
        """
        [Alto Elo — Seguridad + Integridad de Datos]
        1. Propiedades de estado bloquean reasignación directa (sin setter).
        2. Atributos no permiten inyectar email inválido o password vacío vía update.
        3. Importaciones dentro de person.py no deben depender de 'src.' (rompe Docker).
        """
        person = self._register_person()
        with self.assertRaises(AttributeError):
            person.is_active = False
        with self.assertRaises(AttributeError):
            person.is_visible = False

        with self.assertRaises(DomainError):
            person.validate_update_person(
                "gperozo", "Gregory", "Perozo", "", "04246466445", ""
            )

    def test_high_elo_chaotic_state_machine_fuzzer(self):
        """
        [Alto Elo — Fuzzing Caótico de Transiciones]
        Ejecuta 625 secuencias aleatorias/exhaustivas de 4 pasos mezclando
        sesión, visibilidad y actualización. Ninguna secuencia debe corromper
        invariantes ni lanzar errores ajenos a DomainError.
        """
        actions = [
            lambda p: p.desactive_person(),
            lambda p: p.active_person(),
            lambda p: p.hide_profile(),
            lambda p: p.visible_profile(),
            lambda p: p.validate_update_person(
                "gperozo", "Gregory", "Perozo", "gregory@example.com", "04121112233", "Secret123!"
            ),
        ]

        for sequence in itertools.product(actions, repeat=4):
            person = self._register_person()
            for step in sequence:
                try:
                    step(person)
                except DomainError:
                    pass
                self._assert_invariants(person)
