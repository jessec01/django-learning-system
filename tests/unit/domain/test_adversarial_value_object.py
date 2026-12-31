import sys
import unittest
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[3] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.domain.errors.identity_errors import (
    EmailException,
    FirstNameException,
    LastNameException,
    PasswordException,
    PhoneException,
    ValueObjectException,
)
from backend.domain.value_objects.person import (
    ValueObjectPerson,
    _validate_email,
    _validate_first_name,
    _validate_last_name,
    _validate_password,
    _validate_phone,
)


class TestAdversarialValueObject(unittest.TestCase):
    def _make_vo(self, **overrides) -> ValueObjectPerson:
        data = {
            "username": "jcastillo",
            "first_name": "Jesse",
            "last_name": "Castillo",
            "email": "[EMAIL_ADDRESS]",
            "phone": "+584241234567",
            "password": "SecretPassword123",
        }
        data.update(overrides)
        return ValueObjectPerson(**data)

    # ------------------------------------------------------------------
    # Nivel 1: 3 Tests Básicos (Happy Path)
    # ------------------------------------------------------------------
    def test_basic_value_object_equality_and_hashability(self):
        """[Básico 1] Igualdad estructural por valor (==) y uso en set/dict."""
        vo1 = self._make_vo()
        vo2 = self._make_vo()
        vo3 = self._make_vo(first_name="Gregory")

        self.assertEqual(vo1, vo2)
        self.assertNotEqual(vo1, vo3)
        self.assertEqual(len({vo1, vo2, vo3}), 2)

    def test_basic_frozen_immutability_blocks_mutation(self):
        """[Básico 2] @dataclass(frozen=True) impide mutar atributos tras crearlo."""
        vo = self._make_vo()
        with self.assertRaises(FrozenInstanceError):
            # pyrefly: ignore[read-only]
            vo.first_name = "Otro"
        with self.assertRaises(FrozenInstanceError):
            # pyrefly: ignore[read-only]
            vo.email = "otro@example.com"

    def test_basic_validators_accept_valid_inputs(self):
        """[Básico 3] Los 5 validadores aceptan entradas válidas sin lanzar error."""
        _validate_first_name("Jesse")
        _validate_last_name("Castillo")
        _validate_email("jesse@example.com")
        _validate_phone("+584241234567")
        _validate_password("SecretPassword123")

    # ------------------------------------------------------------------
    # Nivel 2: Mid Level (Límites y excepciones de dominio por campo)
    # ------------------------------------------------------------------
    def test_mid_validators_reject_empty_short_and_long_inputs(self):
        """
        [Mid] Cada validador rechaza vacío, demasiado corto y > 50 caracteres
        con su excepción específica hija de ValueObjectException.
        """
        cases = [
            (_validate_first_name, FirstNameException, ("", "A", "A" * 51)),
            (_validate_last_name, LastNameException, ("", "B", "B" * 51)),
            (_validate_email, EmailException, ("", "x", "x" * 51)),
            (_validate_phone, PhoneException, ("", "1", "1" * 51)),
            (_validate_password, PasswordException, ("", "12345", "p" * 73)),
        ]
        for validator, expected_exc, bad_values in cases:
            for bad_val in bad_values:
                with self.subTest(validator=validator.__name__, bad_val=bad_val):
                    self.assertTrue(issubclass(expected_exc, ValueObjectException))
                    with self.assertRaises(expected_exc):
                        validator(bad_val)

    # ------------------------------------------------------------------
    # Nivel 3: Hard (Adversarial con Python nativo: __post_init__, strip, repr)
    # ------------------------------------------------------------------
    def test_hard_constructor_cannot_create_invalid_value_object(self):
        """
        [Hard 1 — Bypass de Constructor]
        Un Value Object nunca debe poder instanciarse con datos inválidos
        saltándose las funciones validate_*() sueltas (exige __post_init__).
        """
        for bad_kwargs in (
            {"first_name": ""},
            {"last_name": "A"},
            {"email": ""},
            {"phone": "1"},
            {"password": "123"},
        ):
            with self.subTest(bad_kwargs=bad_kwargs):  # noqa: SIM117
                with self.assertRaises(
                    ValueObjectException,
                    msg="ValueObjectPerson permitió crearse en estado inválido sin __post_init__.",
                ):
                    self._make_vo(**bad_kwargs)

    def test_hard_whitespace_only_bypass_rejected(self):
        """
        [Hard 2 — Ataque de Espacios en Blanco]
        Strings de solo espacios ('   ', '      ') engañan a `len(s) >= 2`
        o `len(s) >= 6` si no se normaliza con .strip().
        """
        with self.assertRaises(FirstNameException):
            _validate_first_name("   ")
        with self.assertRaises(LastNameException):
            _validate_last_name("   ")
        with self.assertRaises(PasswordException):
            _validate_password("      ")
        with self.assertRaises(ValueObjectException):
            self._make_vo(first_name="   ", password="      ")

    def test_hard_replace_bypass_and_secret_leak_in_repr(self):
        """
        [Hard 3 — Bypass con dataclasses.replace() y Fuga de Secreto]
        1. dataclasses.replace(vo, first_name='') debe re-disparar __post_init__.
        2. repr(vo) y str(vo) nunca deben exponer password (field(repr=False)).
        """
        vo = self._make_vo()
        self.assertNotIn("SecretPassword123", repr(vo))
        self.assertNotIn("SecretPassword123", str(vo))

        with self.assertRaises(ValueObjectException):
            replace(vo, first_name="")
        with self.assertRaises(ValueObjectException):
            replace(vo, password="123")

    def test_hard_type_confusion_and_none_injection(self):
        """
        [Hard 4 — Confusión de Tipos (Duck Typing Abuse)]
        Pasar una lista ['a', 'b'] (len == 2) o None o un int no debe colarse
        ni romper con TypeError: debe lanzar ValueObjectException controlada.
        """
        for bad_input in (None, 12345, ["a", "b"]):
            with self.subTest(bad_input=bad_input):
                with self.assertRaises(ValueObjectException):
                    _validate_first_name(bad_input)  # type: ignore[arg-type]
                with self.assertRaises(ValueObjectException):
                    self._make_vo(first_name=bad_input)  # type: ignore[arg-type]
