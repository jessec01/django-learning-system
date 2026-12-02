import itertools
import sys
import unittest
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[2] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import DomainError


class AdversarialBusinessRules(unittest.TestCase):
    def _make_person(self) -> Person:
        return Person(
            username="gperozo",
            first_name="Gregory",
            last_name="Perozo",
            email="gregory@example.com",
            phone="04246466445",
            password="hashed_secret_value",
        )

    def _assert_invariants(self, person: Person, context: str = "") -> None:
        """
        Invariantes universales que JAMÁS pueden romperse sin importar
        qué secuencia caótica de métodos o ataques se ejecuten.
        """
        prefix = f"[{context}] " if context else ""
        self.assertIsInstance(person.is_active, bool)
        self.assertIsInstance(person.is_visible, bool)

        # Regla dura: si la sesión está inactiva, el perfil JAMÁS puede estar visible.
        if not person.is_active:
            self.assertFalse(
                person.is_visible,
                msg=(
                    f"{prefix}INVARIANTE ROTA: is_active=False pero is_visible=True. "
                    "Al desactivar la sesión, is_visible debe apagarse (False) y "
                    "no se debe permitir visible_profile() mientras esté inactiva."
                ),
            )

    def test_person_is_not_anemic_and_starts_with_valid_domain_state(self):
        """
        [Experto en su área]
        Person no es una bolsa anémica de atributos: debe nacer activa
        (is_active=True), visible por defecto (is_visible=True) y nunca
        exponer la contraseña en repr/str.
        """
        person = self._make_person()
        self.assertTrue(person.is_active)
        self.assertTrue(person.is_visible)
        self._assert_invariants(person)
        self.assertNotIn("hashed_secret_value", repr(person))
        self.assertNotIn("hashed_secret_value", str(person))

    def test_cannot_create_person_with_empty_or_invalid_identity_fields(self):
        """
        [Invariantes de Creación]
        Si los datos base son inválidos (username/nombre/email/clave vacíos),
        debe lanzar DomainError.
        """
        invalid_cases = [
            {"username": ""},
            {"first_name": ""},
            {"first_name": "   "},
            {"email": ""},
            {"password": ""},
        ]
        for overrides in invalid_cases:
            kwargs = {
                "username": "gperozo",
                "first_name": "Gregory",
                "last_name": "Perozo",
                "email": "gregory@example.com",
                "phone": "04246466445",
                "password": "hashed_secret_value",
                **overrides,
            }
            with self.subTest(overrides=overrides):
                with self.assertRaises(DomainError):
                    Person(**kwargs)

    def test_encapsulation_blocks_direct_state_bypass(self):
        """
        [Adversarial — Bypass de Encapsulación]
        No se debe poder mutar directamente person.is_active = False ni
        person.is_visible = False saltándose los métodos de dominio.
        """
        person = self._make_person()
        with self.assertRaises((AttributeError, TypeError)):
            person.is_active = False
        with self.assertRaises((AttributeError, TypeError)):
            person.is_visible = False

    def test_inactivity_shuts_down_session_and_blocks_visibility_and_edits(self):
        """
        [Reglas de Sesión Inactiva]
        - La inactividad apaga la sesión (is_active=False) y corta la visibilidad (is_visible=False).
        - Con sesión inactiva NO puede volverlo visible, NO puede ocultarlo y
          NO puede modificar datos del perfil.
        """
        person = self._make_person()
        person.desactive_person()

        self.assertFalse(
            person.is_active,
            msg="desactive_person() debe dejar is_active=False.",
        )
        self.assertFalse(
            person.is_visible,
            msg="Al desactivar la sesión con desactive_person(), is_visible también debe pasar a False.",
        )
        self._assert_invariants(person, context="tras desactive_person()")

        with self.assertRaises(
            DomainError,
            msg="No debe permitir visible_profile() si la sesión está inactiva.",
        ):
            person.visible_profile()
        with self.assertRaises(
            DomainError,
            msg="No debe permitir hide_profile() si la sesión está inactiva.",
        ):
            person.hide_profile()
        with self.assertRaises(
            DomainError,
            msg="No debe permitir validate_update_person() si la sesión está inactiva.",
        ):
            person.validate_update_person(
                "gperozo", "Gregory", "Perozo", "gregory@example.com", "04120000000", "hashed_secret_value"
            )

        self._assert_invariants(person)

    def test_hidden_profile_cannot_be_hidden_again_or_updated(self):
        """
        [Reglas de Perfil Oculto]
        - Estando activa y visible, puede ocultar el perfil (is_visible=False).
        - Estando oculto: NO puede volver a ocultarse ni actualizar el perfil.
        - Estando oculto y con sesión activa: SÍ puede volver a ser visible.
        """
        person = self._make_person()
        try:
            person.hide_profile()
        except DomainError as exc:
            self.fail(
                f"Se esperaba poder ocultar un perfil que nace visible (is_visible=True -> False), "
                f"pero hide_profile() lanzó {type(exc).__name__}: {exc}. "
                f"Revisa si la condición en hide_profile() está invertida (debe fallar cuando NO es visible)."
            )
        self.assertFalse(person.is_visible, msg="hide_profile() debe dejar is_visible=False.")

        with self.assertRaises(
            DomainError,
            msg="Estando oculto (is_visible=False), volver a llamar hide_profile() debe lanzar DomainError.",
        ):
            person.hide_profile()
        with self.assertRaises(
            DomainError,
            msg="Estando oculto (is_visible=False), validate_update_person() debe lanzar DomainError.",
        ):
            person.validate_update_person(
                "gperozo", "Gregory", "Perozo", "gregory@example.com", "04120000000", "hashed_secret_value"
            )

        try:
            person.visible_profile()
        except DomainError as exc:
            self.fail(
                f"Se esperaba poder mostrar un perfil oculto con sesión activa (is_visible=False -> True), "
                f"pero visible_profile() lanzó {type(exc).__name__}: {exc}. "
                f"Revisa si la condición en visible_profile() está invertida."
            )
        self.assertTrue(person.is_visible, msg="visible_profile() debe dejar is_visible=True.")
        person.validate_update_person(
            "gperozo", "Gregory", "Perozo", "gregory@example.com", "04120000000", "hashed_secret_value"
        )
        self.assertEqual(person.phone, "04120000000")
        self._assert_invariants(person)

    def test_high_elo_chaotic_state_machine_fuzzer_never_breaks_invariants(self):
        """
        [Alto Elo — Chaos / Fuzzing Exhaustivo de Transiciones]
        Ejecuta todas las permutaciones caóticas de 4 pasos sobre el ciclo de
        vida de Person. Cada transición ilegal debe ser rechazada con DomainError,
        y tras CADA paso los invariantes del dominio deben mantenerse intactos.
        """
        actions = [
            ("desactive_person", lambda p: p.desactive_person()),
            ("active_person", lambda p: p.active_person()),
            ("hide_profile", lambda p: p.hide_profile()),
            ("visible_profile", lambda p: p.visible_profile()),
            (
                "validate_update_person",
                lambda p: p.validate_update_person(
                    "gperozo", "Gregory", "Perozo", "gregory@example.com", "04120000000", "hashed_secret_value"
                ),
            ),
        ]

        for sequence in itertools.product(actions, repeat=4):
            person = self._make_person()
            history: list[str] = []
            for name, step in sequence:
                history.append(name)
                try:
                    step(person)
                except DomainError:
                    pass
                self._assert_invariants(person, context=f"secuencia={' -> '.join(history)}")
