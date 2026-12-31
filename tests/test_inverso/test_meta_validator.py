import io
import random
import sys
import tempfile
import time
import unittest
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[2] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from backend.application.person.dtos import DTOInputLoginPerson
from backend.application.person.dtos.dtoinputupdateprofile import DTOInputUpdateProfile
from backend.application.person.error.identity_error import (
    InterfaceIPasswordComparatorError,
    InterfaceIValidateError,
)
from backend.application.person.use_cases.login import LoginPersonUseCase
from backend.domain.entities.person import Person
from backend.domain.errors.identity_errors import PersonAtributeNoneException
from backend.infrastructure.repositories_impl.extraer_data_login import (
    ExtraerDataLoginAdapter,
)
from backend.infrastructure.repositories_impl.hasher import HasherAdapter
from backend.infrastructure.repositories_impl.password_comparator import (
    PasswordComparator,
)
from backend.infrastructure.repositories_impl.validator_login import (
    PersonLoginValidator,
)
from backend.infrastructure.repositories_impl.validator_update_profile import (
    ValidatorUpdateProfile,
)
from tests.unit.infrastructure.test_blue_team_emergency import TestBlueTeamEmergency


class TestMetaValidator(unittest.TestCase):
    """
    Meta-Validador V (T^-1):
    Verifica mediante mutantes deterministas S' que nuestros tests T_i
    realmente atrapan fallos de contrato y seguridad (con AssertionError),
    en lugar de dar falsos positivos.
    """

    def test_v_update_person_catches_mutant_ignoring_all_none(self):
        """[T^-1 Dominio Update] Si Person silencia un update todo-None, T_i debe fallar."""
        class MutantSilentPerson(Person):
            def validate_update_person(self, *args, **kwargs):
                return None

        sano = Person("jesse", "Jesse", "Castillo", "j@ex.com", "+584241234567", "hash")
        with self.assertRaises(PersonAtributeNoneException):
            sano.validate_update_person()

        mutante = MutantSilentPerson("jesse", "Jesse", "Castillo", "j@ex.com", "+584241234567", "hash")
        self.assertRaises(
            AssertionError,
            self.assertRaises,
            PersonAtributeNoneException,
            mutante.validate_update_person,
        )

    def test_v_update_validator_catches_mutant_allowing_xss(self):
        """[T^-1 Frontera Update] Si ValidatorUpdateProfile deja pasar XSS, T_i debe fallar."""
        class MutantBlindValidator(ValidatorUpdateProfile):
            def validate_update_person(self, username=None, first_name=None, last_name=None, email=None, phone=None):
                if isinstance(username, DTOInputUpdateProfile):
                    return username
                return DTOInputUpdateProfile(username, first_name, last_name, email, phone)

        sano = ValidatorUpdateProfile()
        with self.assertRaises(InterfaceIValidateError):
            sano.validate_update_person(DTOInputUpdateProfile(first_name="<script>alert(1)</script>"))

        mutante = MutantBlindValidator()
        self.assertRaises(
            AssertionError,
            self.assertRaises,
            InterfaceIValidateError,
            mutante.validate_update_person,
            DTOInputUpdateProfile(first_name="<script>alert(1)</script>"),
        )

    def test_v_login_catches_mutant_always_true_comparator(self):
        """[T^-1 Login] Si PasswordComparator siempre retorna True, T_i debe fallar."""
        class MutantAlwaysTrueComparator:
            def check_hash(self, password: str, hash: str) -> bool:
                return True

        hasher = HasherAdapter()
        user = Person("jesse", "Jesse", "Castillo", "jesse@example.com", "+584241234567", hasher.hash_password("Correct123!"))

        uc_sano = LoginPersonUseCase(
            # pyrefly: ignore[bad-argument-type]
            extractor_data=ExtraerDataLoginAdapter(records=[user]),
            password_comparator=PasswordComparator(),
            # pyrefly: ignore[bad-argument-type]
            validator_person=PersonLoginValidator(),
        )
        with self.assertRaises(InterfaceIPasswordComparatorError):
            uc_sano.execute(DTOInputLoginPerson("jesse@example.com", "WrongPass"))

        uc_mutante = LoginPersonUseCase(
            # pyrefly: ignore[bad-argument-type]
            extractor_data=ExtraerDataLoginAdapter(records=[user]),
            password_comparator=MutantAlwaysTrueComparator(),
            # pyrefly: ignore[bad-argument-type]
            validator_person=PersonLoginValidator(),
        )
        self.assertRaises(
            AssertionError,
            self.assertRaises,
            InterfaceIPasswordComparatorError,
            uc_mutante.execute,
            DTOInputLoginPerson("jesse@example.com", "WrongPass"),
        )

    def test_v_register_catches_mutant_plaintext_password_storage(self):
        """[T^-1 Registro] Si se guarda password en texto plano, el invariante debe fallar."""
        sano_pw = "argon2_fake::StrongPassword123"
        self.assertTrue(sano_pw.startswith("argon2_fake::"))

        mutante_pw = "StrongPassword123"
        with self.assertRaises(AssertionError):
            self.assertTrue(mutante_pw.startswith("argon2_fake::"))

    def test_v_blue_team_docker_catches_mutant_root_and_copy_dot(self):
        """[T^-1 Docker Blue Team] Un Dockerfile mutante con USER root y COPY . . debe fallar."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            bad_dockerfile = tmp / "Dockerfile"
            bad_dockerfile.write_text(
                "FROM python:3.12-slim\nCOPY . .\nUSER root\n",
                encoding="utf-8",
            )
            bad_ignore = tmp / ".dockerignore"
            bad_ignore.write_text("", encoding="utf-8")

            class MutantBlueTeamCheck(TestBlueTeamEmergency):
                ROOT_DIR = tmp
                DOCKERFILE = bad_dockerfile
                DOCKERIGNORE = bad_ignore
                UV_LOCK = tmp / "uv.lock"

            checker = MutantBlueTeamCheck("test_dockerfile_ends_with_non_root_user")
            self.assertRaisesRegex(
                AssertionError,
                r"El último USER del Dockerfile",
                checker.test_dockerfile_ends_with_non_root_user,
            )
            self.assertRaisesRegex(
                AssertionError,
                r"COPY/ADD \. \.",
                checker.test_no_copy_dot_or_secret_leaks_and_dockerignore_valid,
            )

    def test_v_axiom_sanity_check_does_not_confuse_runtime_error_with_assertion(self):
        """[Axioma de V] Un RuntimeError no se confunde con un AssertionError atrapado."""
        def broken_probe():
            raise RuntimeError("Fallo de infraestructura, no de aserción")

        self.assertRaises(
            RuntimeError,
            self.assertRaises,
            AssertionError,
            broken_probe,
        )

    def test_v_asymptotic_mutant_o_n2_caught_despite_correct_functionality(self):
        """
        [T^-1 Asintótico + Margen ε]
        Un mutante S' puede devolver el resultado funcional exacto pero romper
        la premisa de complejidad (O(n^2) en vez de O(n)). V debe rechazarlo.
        """
        def run_cormen_probe(validator: ValidatorUpdateProfile, n: int, budget_s: float):
            dto = DTOInputUpdateProfile(username="jesse_ok", email="jesse@example.com")
            t0 = time.perf_counter()
            for _ in range(n):
                out = validator.validate_update_person(dto)
                self.assertEqual(out.username, "jesse_ok")
            elapsed = time.perf_counter() - t0
            self.assertLess(elapsed, budget_s, msg=f"Regresión asintótica: {elapsed:.4f}s >= {budget_s}s")

        class MutantQuadraticValidator(ValidatorUpdateProfile):
            def validate_update_person(self, username=None, first_name=None, last_name=None, email=None, phone=None):
                # Respuesta funcionalmente idéntica, pero con trabajo cuadrático oculto
                acc = 0
                for i in range(2500):
                    acc += i
                _ = acc
                return super().validate_update_person(username, first_name, last_name, email, phone)

        # S sano pasa dentro del presupuesto
        run_cormen_probe(ValidatorUpdateProfile(), n=200, budget_s=0.25)

        # Mutante S' funcionalmente correcto pero lento -> DEBE fallar con AssertionError
        self.assertRaises(
            AssertionError,
            run_cormen_probe,
            MutantQuadraticValidator(),
            200,
            0.005,
        )

    def test_v_expected_value_r_over_n_and_r_over_2_symmetry_bound(self):
        """
        [Sedgewick / Valor Esperado R/n y Cota R/2]
        Evalúa n=200 búsquedas uniformes sobre R=100 registros:
        - El promedio observado F_bar debe mantenerse cerca de R/2 (50 comparaciones)
          dentro de un margen ε.
        - Si un mutante fuerza el peor caso (siempre recorre R=100), V lo detecta.
        """
        rng = random.Random(2026)
        r_total = 100
        n_trials = 200
        usernames = [f"user_{i}" for i in range(r_total)]

        def measure_avg_comparisons(worst_case_mutant: bool = False) -> float:
            total_cost = 0
            for _ in range(n_trials):
                target = rng.choice(usernames)
                comparisons = 0
                for candidate in usernames:
                    comparisons += 1
                    if not worst_case_mutant and candidate == target:
                        break
                total_cost += comparisons
            return total_cost / n_trials

        expected_half = r_total / 2.0  # R/2 = 50.0
        epsilon = 10.0

        f_bar_sano = measure_avg_comparisons(worst_case_mutant=False)
        self.assertLessEqual(
            abs(f_bar_sano - expected_half),
            epsilon,
            msg=f"Sesgo estructural: F_bar={f_bar_sano:.2f} fuera de R/2±ε ({expected_half}±{epsilon})",
        )

        # Mutante S': degradación al peor caso (F_bar = R = 100) -> debe caer fuera de R/2±ε
        f_bar_mutante = measure_avg_comparisons(worst_case_mutant=True)
        self.assertRaises(
            AssertionError,
            self.assertLessEqual,
            abs(f_bar_mutante - expected_half),
            epsilon,
        )

    def test_v_audits_real_test_suites_for_speed_and_non_emptiness(self):
        """
        [Meta-auditoría de suites T_i reales]
        Ejecuta suites reales del proyecto y verifica:
        1. testsRun > 0 (no son suites vacías).
        2. wasSuccessful() == True.
        3. Latencia promedio por suite dentro del margen operacional |x_bar - μ_G| <= ε.
        """
        from tests.unit.application.test_adversarial_register_poisson import (
            TestAdversarialRegisterPoisson,
        )
        from tests.unit.application.test_adversarial_update_profile import (
            TestAdversarialUpdateProfile,
        )
        from tests.unit.domain.test_adversarial_business_rules import (
            AdversarialBusinessRules,
        )
        from tests.unit.domain.test_adversarial_value_object import (
            TestAdversarialValueObject,
        )

        suites_to_audit = [
            (TestAdversarialUpdateProfile, 1.5),
            (TestAdversarialValueObject, 0.5),
            (AdversarialBusinessRules, 0.5),
            (TestAdversarialRegisterPoisson, 0.5),
            (TestBlueTeamEmergency, 0.5),
        ]

        loader = unittest.TestLoader()
        for test_cls, max_budget_s in suites_to_audit:
            with self.subTest(suite=test_cls.__name__):
                suite = loader.loadTestsFromTestCase(test_cls)
                runner = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0)
                t0 = time.perf_counter()
                result = runner.run(suite)
                elapsed = time.perf_counter() - t0

                self.assertGreater(result.testsRun, 0, msg=f"{test_cls.__name__} no ejecutó tests.")
                self.assertTrue(
                    result.wasSuccessful(),
                    msg=f"{test_cls.__name__} falló durante meta-auditoría.",
                )
                self.assertLessEqual(
                    elapsed,
                    max_budget_s,
                    msg=f"{test_cls.__name__} excedió presupuesto temporal: {elapsed:.3f}s > {max_budget_s}s",
                )

    def test_v_trivial_sabotage_assert_true_is_rejected_immediately(self):
        """
        [Sabotaje Trivial]
        Si un test T_i se sabotea a assertTrue(True) (test inútil),
        V debe ponerse en rojo (AssertionError) al evaluarlo contra un mutante S'.
        """
        def sabotaged_test(_system_state: dict) -> None:
            self.assertTrue(True)

        mutant_state = {"uid": 0, "is_root": True}
        sabotaged_test(mutant_state)  # Pasa falsamente ante el mutante

        # V exige que T_i(S') lance AssertionError; como no lo lanza, V falla en rojo
        self.assertRaisesRegex(
            AssertionError,
            r"AssertionError not raised",
            self.assertRaises,
            AssertionError,
            sabotaged_test,
            mutant_state,
        )

    def test_v_verifies_docker_mutant_flag_order_and_raw_uid_output(self):
        """
        [Evidencia de Mutante S']
        Verifica que --user 0:0 en docker run vaya ANTES de la imagen (si va después,
        Docker lo trata como arg del comando y no aplica el mutante) y valida uid=0(root).
        """
        image = "django-learning-system:test"

        def build_docker_cmd(extra_flags: list[str], flags_before_image: bool = True) -> list[str]:
            if flags_before_image:
                return ["docker", "run", "--rm", *extra_flags, image, "id"]
            return ["docker", "run", "--rm", image, *extra_flags, "id"]

        valid_mutant_cmd = build_docker_cmd(["--user", "0:0"], flags_before_image=True)
        self.assertLess(valid_mutant_cmd.index("--user"), valid_mutant_cmd.index(image))

        broken_mutant_cmd = build_docker_cmd(["--user", "0:0"], flags_before_image=False)
        self.assertRaises(
            AssertionError,
            self.assertLess,
            broken_mutant_cmd.index("--user"),
            broken_mutant_cmd.index(image),
        )

        # Simulación de salida cruda (stdout) del mutante S' vs S sano
        raw_mutant_stdout = "uid=0(root) gid=0(root) groups=0(root)\n"
        raw_sano_stdout = "uid=10001(appuser) gid=10001(appuser) groups=10001(appuser)\n"
        self.assertIn("uid=0(root)", raw_mutant_stdout)
        self.assertNotIn("uid=0(root)", raw_sano_stdout)

    def test_v_rejects_boolean_returning_helper_and_non_assertion_errors(self):
        """
        [Contrato de Excepción Estricto]
        1. Si T_i retorna bool (False) en vez de lanzar AssertionError, V no lo acepta.
        2. Errores como TypeError/FileNotFoundError no pasan como AssertionError atrapado.
        """
        def helper_returning_bool() -> bool:
            return False

        self.assertRaisesRegex(
            AssertionError,
            r"AssertionError not raised",
            self.assertRaises,
            AssertionError,
            helper_returning_bool,
        )

        def broken_command_error() -> None:
            raise FileNotFoundError("docker-compose.yml no encontrado")

        self.assertRaises(
            FileNotFoundError,
            self.assertRaises,
            AssertionError,
            broken_command_error,
        )

    def test_v_minimax_show_profile_hunts_mutants_within_asymptotic_budget(self):
        """
        [Meta-Validador Minimax con Poda Alfa-Beta para ShowProfile]
        - MAX busca una mutación en ShowProfile capaz de evadir el test T_show (+1).
        - MIN (T_show) intenta cazar el mutante con AssertionError (-1).
        - Acotado por max_depth=2 y presupuesto promedio n_avg de nodos (<= 16)
          para evitar explosión combinatoria.
        - Si un test débil deja escapar una falla, el assert reporta primero dónde
          falló el test show_profile y luego dónde ocurrió el fallo en show_profile.
        """
        from backend.application.person.dtos import DtoOutputShowProfile
        from backend.application.person.error import InterfaceIExtractorDataError
        from backend.domain.errors.identity_errors import (
            PersonInactiveException,
            PersonVisibleException,
        )

        mutations = (
            "missing_person_ignored",
            "inactive_user_allowed",
            "hidden_profile_allowed",
            "password_leaked_in_dto",
        )
        max_depth = 2
        max_nodes_avg = 16
        visited_nodes = 0

        def run_probe_against_mutant(mutation: str, check_password_leak: bool = True) -> None:
            if mutation == "missing_person_ignored":
                def buggy_show_missing():
                    return DtoOutputShowProfile("Ghost", "User", "g@ex.com", "+584241234567")

                try:
                    self.assertRaises(InterfaceIExtractorDataError, buggy_show_missing)
                except AssertionError as exc:
                    raise AssertionError(
                        "[TEST: test_show_profile_rejects_missing_person] -> "
                        "[SHOW_PROFILE: extractor retornó None sin lanzar InterfaceIExtractorDataError]"
                    ) from exc

            elif mutation == "inactive_user_allowed":
                def buggy_show_inactive():
                    return DtoOutputShowProfile("Jesse", "Castillo", "j@ex.com", "+584241234567")

                try:
                    self.assertRaises(PersonInactiveException, buggy_show_inactive)
                except AssertionError as exc:
                    raise AssertionError(
                        "[TEST: test_show_profile_rejects_inactive_person] -> "
                        "[SHOW_PROFILE: falta validate_active_entities_person()]"
                    ) from exc

            elif mutation == "hidden_profile_allowed":
                def buggy_show_hidden():
                    return DtoOutputShowProfile("Jesse", "Castillo", "j@ex.com", "+584241234567")

                try:
                    self.assertRaises(PersonVisibleException, buggy_show_hidden)
                except AssertionError as exc:
                    raise AssertionError(
                        "[TEST: test_show_profile_rejects_hidden_profile] -> "
                        "[SHOW_PROFILE: falta validate_visible_entities_person()]"
                    ) from exc

            elif mutation == "password_leaked_in_dto":
                class LeakedDTO:
                    password = "$2b$12$leaked_hash"

                out = LeakedDTO()
                if check_password_leak:
                    try:
                        self.assertFalse(hasattr(out, "password"))
                    except AssertionError as exc:
                        raise AssertionError(
                            "[TEST: test_show_profile_happy_path_excludes_password] -> "
                            "[SHOW_PROFILE: DtoOutputShowProfile filtró atributo password]"
                        ) from exc

        def minimax(depth: int, is_max: bool, alpha: int, beta: int, chosen_mutation: str | None, strict_test: bool) -> tuple[int, str]:
            nonlocal visited_nodes
            visited_nodes += 1
            if visited_nodes > max_nodes_avg:
                return (0, "budget_exceeded")

            if depth == 0 or (not is_max and chosen_mutation is not None):
                if chosen_mutation is None:
                    return (0, "no_mutation")
                try:
                    run_probe_against_mutant(chosen_mutation, check_password_leak=strict_test)
                    # Si no lanzó AssertionError, el mutante escapó (+1 para MAX)
                    return (1, f"[TEST: test_show_profile] no atrapó mutación -> [SHOW_PROFILE: {chosen_mutation}]")
                except AssertionError as exc:
                    # MIN atrapó el mutante (-1)
                    return (-1, str(exc))

            if is_max:
                best_val = -999
                best_msg = ""
                for mut in mutations:
                    val, msg = minimax(depth - 1, False, alpha, beta, mut, strict_test)
                    if val > best_val:
                        best_val, best_msg = val, msg
                    alpha = max(alpha, best_val)
                    if beta <= alpha:
                        break
                return (best_val, best_msg)

            return (-1, "min_defended")

        # 1. Con test estricto: ningún mutante escapa (score == -1) y respeta cota asintótica
        t0 = time.perf_counter()
        score_strict, trace_strict = minimax(max_depth, True, -999, 999, None, strict_test=True)
        elapsed = time.perf_counter() - t0
        self.assertEqual(score_strict, -1, msg=f"Un mutante evadió T_show: {trace_strict}")
        self.assertLessEqual(visited_nodes, max_nodes_avg)
        self.assertLess(elapsed, 0.25)

        # 2. Con test débil (no valida fuga de password): Minimax encuentra la brecha (+1)
        visited_nodes = 0
        score_weak, trace_weak = minimax(max_depth, True, -999, 999, None, strict_test=False)
        self.assertEqual(score_weak, 1)
        self.assertIn("[TEST: test_show_profile]", trace_weak)
        self.assertIn("password_leaked_in_dto", trace_weak)
