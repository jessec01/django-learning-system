import sys
import unittest
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[2] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import (
    DomainError,
    EntityEmptyException,
    EntityException,
    PersonActiveException,
    PersonException,
    PersonHideException,
    PersonInactiveException,
    PersonVisibleException,
    ValueObjectException,
)
from backend.domain.value_objects.person import _validate_first_name


class TestDomainExceptionContract(unittest.TestCase):
    GENERIC_EXCEPTIONS = (ValueError, TypeError, RuntimeError, KeyError, AttributeError)

    def _make_person(self) -> Person:
        return Person(
            username="gperozo",
            first_name="Gregory",
            last_name="Perozo",
            email="gregory@example.com",
            phone="04246466445",
            password="hashed_secret_value",
        )

    def _assert_domain_exception(
        self, expected_exc, expected_parent, callable_fn, *args, **kwargs
    ):
        self.assertTrue(
            issubclass(expected_exc, DomainError),
            msg=f"{expected_exc.__name__} debe heredar de DomainError.",
        )
        self.assertTrue(
            issubclass(expected_exc, expected_parent),
            msg=f"{expected_exc.__name__} debe heredar de {expected_parent.__name__}.",
        )
        with self.assertRaises(expected_exc) as ctx:
            callable_fn(*args, **kwargs)
        self.assertNotIsInstance(
            ctx.exception,
            self.GENERIC_EXCEPTIONS,
            msg=f"Se lanzó excepción genérica en lugar de dominio: {type(ctx.exception)}",
        )
        self.assertTrue(
            str(ctx.exception).strip(),
            msg=f"{expected_exc.__name__} debe tener un mensaje descriptivo.",
        )

    def test_domain_exception_hierarchy_contract(self):
        """
        Verifica la jerarquía estricta:
        DomainError -> EntityException -> PersonException -> Person*Exception
        DomainError -> ValueObjectException
        """
        self.assertTrue(issubclass(EntityException, DomainError))
        self.assertTrue(issubclass(EntityEmptyException, EntityException))
        self.assertTrue(issubclass(PersonException, EntityException))
        self.assertTrue(issubclass(ValueObjectException, DomainError))
        self.assertFalse(issubclass(ValueObjectException, EntityException))

        for exc_cls in (
            PersonVisibleException,
            PersonInactiveException,
            PersonActiveException,
            PersonHideException,
        ):
            with self.subTest(exc_cls=exc_cls.__name__):
                self.assertTrue(issubclass(exc_cls, PersonException))
                self.assertFalse(issubclass(exc_cls, self.GENERIC_EXCEPTIONS))

    def test_entity_empty_fields_raise_entity_empty_exception(self):
        """
        Al crear o actualizar Person con campos vacíos o solo espacios,
        debe lanzar EntityEmptyException (hija de EntityException -> DomainError).
        """
        for bad_kwargs in (
            {"username": ""},
            {"first_name": "   "},
            {"email": ""},
            {"password": ""},
        ):
            data = {
                "username": "gperozo",
                "first_name": "Gregory",
                "last_name": "Perozo",
                "email": "gregory@example.com",
                "phone": "04246466445",
                "password": "hashed_secret_value",
                **bad_kwargs,
            }
            with self.subTest(bad_kwargs=bad_kwargs):
                self._assert_domain_exception(
                    EntityEmptyException, EntityException, Person, **data
                )

        person = self._make_person()
        self._assert_domain_exception(
            EntityEmptyException,
            EntityException,
            person.validate_update_person,
            "gperozo",
            "   ",
            "Perozo",
            "gregory@example.com",
            "04246466445",
            "hashed_secret_value",
        )

    def test_person_session_lifecycle_raises_specific_person_exceptions(self):
        """
        Reglas de sesión sobre la entidad real Person:
        - active_person() estando activa -> PersonActiveException
        - desactive_person() / hide_profile() / visible_profile() /
          validate_active_entities_person() / validate_update_person() estando inactiva
          -> PersonInactiveException
        """
        person = self._make_person()
        self._assert_domain_exception(
            PersonActiveException, PersonException, person.active_person
        )

        person.desactive_person()
        for action in (
            person.desactive_person,
            person.hide_profile,
            person.visible_profile,
            person.validate_active_entities_person,
        ):
            with self.subTest(action=action.__name__):
                self._assert_domain_exception(
                    PersonInactiveException, PersonException, action
                )

        self._assert_domain_exception(
            PersonInactiveException,
            PersonException,
            person.validate_update_person,
            "gperozo",
            "Gregory",
            "Perozo",
            "gregory@example.com",
            "04246466445",
            "hashed_secret_value",
        )

    def test_person_visibility_lifecycle_raises_specific_person_exceptions(self):
        """
        Reglas de visibilidad sobre la entidad real Person:
        - visible_profile() estando ya visible -> PersonVisibleException
        - hide_profile() estando ya oculto -> PersonHideException
        - validate_visible_entities_person() / validate_update_person() estando oculto
          -> PersonVisibleException
        """
        person = self._make_person()
        self._assert_domain_exception(
            PersonVisibleException, PersonException, person.visible_profile
        )

        person.hide_profile()
        self._assert_domain_exception(
            PersonHideException, PersonException, person.hide_profile
        )
        self._assert_domain_exception(
            PersonVisibleException,
            PersonException,
            person.validate_visible_entities_person,
        )
        self._assert_domain_exception(
            PersonVisibleException,
            PersonException,
            person.validate_update_person,
            "gperozo",
            "Gregory",
            "Perozo",
            "gregory@example.com",
            "04246466445",
            "hashed_secret_value",
        )

    def test_value_object_raises_value_object_exception_not_value_error(self):
        """
        Value Objects (_validate_first_name) deben lanzar una excepción que herede
        de ValueObjectException (y DomainError), NUNCA ValueError genérico.
        """
        for bad_name in ("", "A", "A" * 51):
            with self.subTest(bad_name=bad_name):
                self._assert_domain_exception(
                    ValueObjectException, DomainError, _validate_first_name, bad_name
                )
