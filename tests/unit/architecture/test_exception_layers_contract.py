import ast
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]
SRC_DIR = str(ROOT_DIR / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.application.person.dtos.dtoinputregisterperson import (
    DTOInputRegisterPerson,
)
from backend.application.person.error.identity_error import (
    ApplicationError,
    ApplicationPersonError,
    DTOError,
    DTOInError,
    DTOOutError,
    InterfaceIExtractorDataError,
    InterfaceIExtraerDataLoginError,
    InterfaceIHasherError,
    InterfaceIPasswordComparatorError,
    InterfaceIValidateError,
    InterfaceIValidatePersonLogin,
    InterfaceIValidatePersonRegister,
    InterfaceIValidateUpdatePersonError,
    InterfacesError,
    UseCaseError,
)
from backend.application.person.use_cases.delete_persons import UseCaseDeletePersons
from backend.application.person.use_cases.detail_persons import UseCaseDetailPersons
from backend.application.person.use_cases.register_person import RegisterPersonUseCase
from backend.domain.domainservice.authorize import AuthorizeDomainService
from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import (
    DomainError,
    EmailException,
    EntityEmptyException,
    EntityException,
    FirstNameException,
    LastNameException,
    PasswordException,
    PersonActiveException,
    PersonAtributeNoneException,
    PersonEqualValueUpdateException,
    PersonException,
    PersonHideException,
    PersonInactiveException,
    PersonUpdateProfileException,
    PersonVisibleException,
    PhoneException,
    UsernameException,
    ValueObjectException,
)
from backend.domain.service.roles import Actions, ResourcePermissions, Rols


class TestExceptionLayersContract(unittest.TestCase):
    """Audita contratos estrictos de excepciones en Domain y Application."""

    DOMAIN_DIR = ROOT_DIR / "src" / "backend" / "domain"
    APPLICATION_DIR = ROOT_DIR / "src" / "backend" / "application"
    GENERIC_BUILTINS = frozenset(
        {"Exception", "ValueError", "TypeError", "RuntimeError", "PermissionError"}
    )

    def test_domain_exceptions_inherit_strictly_from_domain_error(self):
        domain_classes = (
            ValueObjectException,
            UsernameException,
            FirstNameException,
            LastNameException,
            PhoneException,
            EmailException,
            PasswordException,
            EntityException,
            EntityEmptyException,
            PersonException,
            PersonVisibleException,
            PersonUpdateProfileException,
            PersonAtributeNoneException,
            PersonEqualValueUpdateException,
            PersonInactiveException,
            PersonActiveException,
            PersonHideException,
        )
        for exc_cls in domain_classes:
            with self.subTest(exc=exc_cls.__name__):
                self.assertTrue(issubclass(exc_cls, DomainError))
                self.assertFalse(issubclass(exc_cls, ApplicationError))

    def test_application_exceptions_inherit_strictly_from_application_error(self):
        app_classes = (
            ApplicationPersonError,
            DTOError,
            DTOInError,
            DTOOutError,
            InterfacesError,
            InterfaceIExtraerDataLoginError,
            InterfaceIExtractorDataError,
            InterfaceIHasherError,
            InterfaceIPasswordComparatorError,
            InterfaceIValidatePersonLogin,
            InterfaceIValidatePersonRegister,
            InterfaceIValidateUpdatePersonError,
            InterfaceIValidateError,
            UseCaseError,
        )
        for exc_cls in app_classes:
            with self.subTest(exc=exc_cls.__name__):
                self.assertTrue(issubclass(exc_cls, ApplicationError))
                self.assertFalse(issubclass(exc_cls, DomainError))

    def test_ast_forbids_generic_raises_and_blind_excepts_in_domain_and_application(
        self,
    ):
        violations: list[str] = []
        for layer_dir in (self.DOMAIN_DIR, self.APPLICATION_DIR):
            for py_file in sorted(layer_dir.rglob("*.py")):
                tree = ast.parse(
                    py_file.read_text(encoding="utf-8"), filename=str(py_file)
                )
                for node in ast.walk(tree):
                    if isinstance(node, ast.Raise) and node.exc is not None:
                        target = (
                            node.exc.func
                            if isinstance(node.exc, ast.Call)
                            else node.exc
                        )
                        if (
                            isinstance(target, ast.Name)
                            and target.id in self.GENERIC_BUILTINS
                        ):
                            violations.append(
                                f"{py_file.relative_to(ROOT_DIR)}:{node.lineno} raise {target.id}"
                            )
                    elif isinstance(node, ast.ExceptHandler) and (
                        node.type is None
                        or (
                            isinstance(node.type, ast.Name)
                            and node.type.id == "Exception"
                        )
                    ):
                        violations.append(
                            f"{py_file.relative_to(ROOT_DIR)}:{node.lineno} except Exception"
                        )

        self.assertEqual(
            violations,
            [],
            msg="Se detectaron excepciones genéricas o except ciegos en Domain/Application:\n"
            + "\n".join(violations),
        )

    def test_runtime_exception_bubbling_preserves_layer_identity(self):
        class _DummyRepo:
            def create_person(self, person: Person) -> Person:
                return person

            def update_person(self, person: Person) -> Person:
                return person

            def delete_person(self, person: Person) -> Person:
                return person

        class _DummyHasher:
            def validate_password(self, password: str) -> bool:
                return True

            def hash_password(self, password: str) -> str:
                return f"h::{password}"

        class _PassThroughValidator:
            def validate_value(self, dto):
                return dto

            def validate_unique_username(self, u):
                return True

            def validate_unique_email(self, e):
                return True

        # 1. Error de dominio (VO) burbujea como DomainError desde UseCase
        uc_reg = RegisterPersonUseCase(
            _DummyRepo(),
            _DummyHasher(),
            # pyrefly: ignore[bad-argument-type]
            _PassThroughValidator(),
        )
        with self.assertRaises(ValueObjectException) as vo_ctx:
            uc_reg.execute(
                DTOInputRegisterPerson(
                    "Jesse", "Castillo", "jcastillo", "j@ex.com", "Strong123", "123"
                )
            )
        self.assertIsInstance(vo_ctx.exception, DomainError)
        self.assertNotIsInstance(vo_ctx.exception, ApplicationError)

        # 2. Error de puerto/extractor burbujea como ApplicationError (InterfaceIExtractorDataError)
        class _EmptyExtractor:
            def extract(self, username):
                return None

        class _Actor:
            def __init__(self, person, rol):
                self.person = person
                self.rol = rol

        owner = Person("owner", "Owner", "One", "o@ex.com", "+584241234567", "h")
        for uc in (
            # pyrefly: ignore[bad-argument-type]
            UseCaseDetailPersons(_EmptyExtractor()),
            # pyrefly: ignore[bad-argument-type]
            UseCaseDeletePersons(_DummyRepo(), _EmptyExtractor()),
        ):
            with self.assertRaises(InterfaceIExtractorDataError) as app_ctx:
                if isinstance(uc, UseCaseDeletePersons):
                    uc.execute(_Actor(owner, Rols.OWNER), "missing", Rols.STUDENT)
                else:
                    uc.execute(_Actor(owner, Rols.OWNER), "missing", Rols.STUDENT)
            self.assertIsInstance(app_ctx.exception, ApplicationError)
            self.assertNotIsInstance(app_ctx.exception, DomainError)

        # 3. Error de autorización en Domain Service debe heredar de DomainError (no PermissionError genérico)
        auth = AuthorizeDomainService()
        with self.assertRaises(DomainError):
            auth.authorize(
                owner, Rols.STUDENT, ResourcePermissions.PERSON, Actions.DELETE
            )
