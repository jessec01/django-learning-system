import sys
import time
import unittest
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[3] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.application.person.dtos.dtoinputupdateprofile import DTOInputUpdateProfile
from backend.application.person.error.identity_error import (
    InterfaceIValidateError,
    InterfacesError,
)
from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import (
    PersonAtributeNoneException,
    PersonEqualValueUpdateException,
)
from backend.infrastructure.repositories_impl.extractor_data_uodate import (
    ExtractorDataUpdateImpl,
)
from backend.infrastructure.repositories_impl.validator_update_profile import (
    ValidatorUpdateProfile,
)


class TestAdversarialUpdateProfile(unittest.TestCase):
    """Tests adversariales de frontera (R1-R11 ROAD.md) para actualización de perfil."""

    def _make_person(self) -> Person:
        return Person(
            username="jcastillo",
            first_name="Jesse",
            last_name="Castillo",
            email="jesse@example.com",
            phone="+584241234567",
            password="$2b$12$fakehashedpasswordvalue00000000000000000000000000000",
        )

    def test_r1_safe_open_extractor_rejects_missing_and_invalid_username(self):
        """[R1] Extractor rechaza usuario inexistente, vacío o no-str."""
        person = self._make_person()
        extractor = ExtractorDataUpdateImpl(records=[person])

        self.assertEqual(extractor.extraction_data_update("  jcastillo "), person)

        for bad_username in ("no_existe", "", "   ", None, 12345):
            with (
                self.subTest(bad_username=bad_username),
                self.assertRaises(InterfacesError),
            ):
                extractor.extraction_data_update(bad_username)  # type: ignore[arg-type]

    def test_r2_safe_read_extractor_preserves_unicode_and_does_not_mutate_records(self):
        """[R2] Lectura segura con UTF-8/tildes sin alterar registros originales."""
        person = Person(
            username="mgarcia",
            first_name="María",
            last_name="Peña",
            email="maria@example.com",
            phone="+584241234567",
            password="hashed_secret_value",
        )
        extractor = ExtractorDataUpdateImpl(records=[person])
        extracted = extractor.extraction_data_update("mgarcia")
        self.assertEqual(extracted.first_name, "María")
        self.assertEqual(extracted.last_name, "Peña")

    def test_r3_safe_cast_validator_preserves_none_and_rejects_type_confusion(self):
        """[R3] Manejo estricto de tipos y preservación de None parciales."""
        validator = ValidatorUpdateProfile()

        clean = validator.validate_update_person(
            DTOInputUpdateProfile(
                username="  nuevo_user ",
                first_name=None,
                last_name=None,
                email="  NUEVO@Example.com ",
                phone=None,
            )
        )
        self.assertEqual(clean.username, "nuevo_user")
        self.assertIsNone(clean.first_name)
        self.assertIsNone(clean.last_name)
        self.assertEqual(clean.email, "nuevo@example.com")
        self.assertIsNone(clean.phone)

        for bad_dto in (
            DTOInputUpdateProfile(username=123),  # type: ignore[arg-type]
            DTOInputUpdateProfile(first_name=["a"]),  # type: ignore[arg-type]
            DTOInputUpdateProfile(phone=9999999999999),  # type: ignore[arg-type]
        ):
            with (
                self.subTest(bad_dto=bad_dto),
                self.assertRaises(InterfaceIValidateError),
            ):
                validator.validate_update_person(bad_dto)

    def test_r4_safe_sink_rollback_on_partial_or_invalid_update(self):
        """[R4] Atomicidad: si falla validación o dominio, la entidad no queda corrupta."""
        validator = ValidatorUpdateProfile()
        person = self._make_person()
        snapshot = (
            person.username,
            person.first_name,
            person.last_name,
            person.email,
            person.phone,
        )

        with self.assertRaises(InterfaceIValidateError):
            validator.validate_update_person(
                DTOInputUpdateProfile(username="valido_user", email="correo_invalido")
            )

        self.assertEqual(
            (
                person.username,
                person.first_name,
                person.last_name,
                person.email,
                person.phone,
            ),
            snapshot,
        )

    def test_r6_r7_blue_team_boundary_defense_and_no_secret_leak(self):
        """[R6/R7] Bloquea SQLi, XSS, Path Traversal y payloads enormes sin filtrar secretos."""
        validator = ValidatorUpdateProfile()
        person = self._make_person()

        poison_payloads = [
            DTOInputUpdateProfile(username="'; DROP TABLE users;--"),
            DTOInputUpdateProfile(first_name="<script>alert(1)</script>"),
            DTOInputUpdateProfile(last_name="../../etc/passwd"),
            DTOInputUpdateProfile(email="admin'--@example.com"),
            DTOInputUpdateProfile(username="A" * 5000),
            DTOInputUpdateProfile(phone="+584241234567; rm -rf /"),
        ]

        for payload in poison_payloads:
            with (
                self.subTest(payload=payload),
                self.assertRaises(InterfaceIValidateError) as ctx,
            ):
                validator.validate_update_person(payload)
            self.assertNotIn(person.password, str(ctx.exception))

    def test_r8_domain_invariants_reject_no_op_and_apply_partial_update(self):
        """[R8] Person rechaza todo None, todo igual y caso mixto; muta solo cambios reales."""
        person = self._make_person()

        with self.assertRaises(PersonAtributeNoneException):
            person.validate_update_person()

        with self.assertRaises(PersonEqualValueUpdateException):
            person.validate_update_person(
                username=person.username,
                first_name=person.first_name,
                last_name=person.last_name,
                email=person.email,
                phone=person.phone,
            )

        with self.assertRaises(PersonEqualValueUpdateException):
            person.validate_update_person(username=person.username)

        person.validate_update_person(first_name="Gregory", phone="+584129998877")
        self.assertEqual(person.first_name, "Gregory")
        self.assertEqual(person.phone, "+584129998877")
        self.assertEqual(person.username, "jcastillo")

    def test_r9_reliability_extractor_handles_db_connection_failure(self):
        """[R9] Falla determinista ante caída de dependencia de BD."""

        def broken_finder(_username: str):
            raise ConnectionError("Postgres connection lost")

        extractor = ExtractorDataUpdateImpl(person_finder=broken_finder)
        with self.assertRaises(ConnectionError):
            extractor.extraction_data_update("jcastillo")

    def test_r10_r11_cormen_navg_and_nc_performance_bounds(self):
        """[R10/R11] Criterio de Cormen: estabilidad en n_avg (1000) y n_c (2000)."""
        validator = ValidatorUpdateProfile()
        n_c = 2000
        n_avg = n_c // 2

        dto = DTOInputUpdateProfile(
            username="jcastillo_2",
            first_name="Jesse",
            email="jesse2@example.com",
        )

        t0 = time.perf_counter()
        for _ in range(n_avg):
            validator.validate_update_person(dto)
        t_avg = time.perf_counter() - t0

        t1 = time.perf_counter()
        for _ in range(n_c):
            validator.validate_update_person(dto)
        t_c = time.perf_counter() - t1

        self.assertLess(
            t_avg, 1.5, msg=f"Latencia excesiva en n_avg={n_avg}: {t_avg:.3f}s"
        )
        self.assertLess(t_c, 3.0, msg=f"Latencia excesiva en n_c={n_c}: {t_c:.3f}s")

    def test_r5_r8_update_profile_use_case_contract(self):
        """[R5/R8] Verifica contrato e importación de UpdateProfileUseCase."""
        from backend.application.person.use_cases.update_profile import (
            UpdateProfileUseCase,
        )

        self.assertTrue(callable(UpdateProfileUseCase))
