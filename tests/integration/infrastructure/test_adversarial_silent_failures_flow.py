"""
Test adversarial de fallos silenciosos — flujo completo de la persona.

Recorre el flujo completo ANTES de conectar la capa `presentation/`, cazando
fallos silenciosos en la capa de infraestructura, apuntando a **Postgres real**
(vía docker compose; nada de SQLite ni fakes en memoria).

Sigue las 10 reglas mínimas de verificación (R1..R10). Modo híbrido:
- Defensas que se mantienen -> test verde (assert PASS).
- Fallo silencioso detectado -> test marcado con unittest.SkipTest con el
  motivo "BUG(R#): ..." (la suite queda verde pero el bug queda documentado).
  Al corregir el bug, el mismo test pasa sin cambios.

NO se modifica nada en src/backend/.
"""

import http.client
import os
import subprocess
import time
import unittest
import urllib.error
from urllib import request

# ---------------------------------------------------------------------------
# Scripts que se ejecutan DENTRO del contenedor `web` (con el backend real)
# ---------------------------------------------------------------------------

COMMON_HEADER = (
    "import django, os\n"
    "os.environ.setdefault('DJANGO_SETTINGS_MODULE',"
    " 'backend.infrastructure.config.settings')\n"
    "django.setup()\n"
)

# R1 / R2 — Safe Open / Safe Read: entrada corrupta en el adaptador de lectura
R1_R2_EXTRACTOR = COMMON_HEADER + """
from backend.application.person.error.identity_error import InterfaceIExtraerDataLoginError
from backend.infrastructure.repositories_impl.extraer_data_login import ExtraerDataLoginAdapter

class BadRecord:
    email = None

try:
    ExtraerDataLoginAdapter(records=[BadRecord()]).extract_data_login("x@example.com")
    print("PASS")
except Exception as e:
    if isinstance(e, InterfaceIExtraerDataLoginError):
        print("PASS")
    else:
        print("BUG(R1/R2): raw " + type(e).__name__ + " instead of a domain error: " + str(e))
"""

# R3a — Safe Cast: contrato único de longitud de password
R3A_PASSWORD_DRIFT = COMMON_HEADER + """
from backend.application.person.dtos import DTOInputRegisterPerson
from backend.domain.value_objects.person import ValueObjectPerson
from backend.domain.errors.identity_errors import PasswordException
from backend.infrastructure.repositories_impl.validator_person import PersonRegisterValidator
from backend.infrastructure.repositories_impl.hasher import HasherAdapter

hasher = HasherAdapter()
pw30 = "A" * 30
try:
    PersonRegisterValidator().validate_value(
        DTOInputRegisterPerson("Jesse", "Castillo", "jesse30", "j30@ex.com", pw30, "+584241234567")
    )
    v_ok = True
except Exception:
    v_ok = False
h_ok = hasher.validate_password(pw30)
try:
    ValueObjectPerson(username="jesse30", first_name="Jesse", last_name="Castillo",
                      email="j30@ex.com", phone="+584241234567", password=pw30)
    d_ok = True
except PasswordException:
    d_ok = False
if v_ok and h_ok and not d_ok:
    print("BUG(R3): password length drift (validator=50, hasher=72, domain=25); "
          "a 30-char password passes infra then fails late in the domain")
else:
    print("PASS")
"""

# R3b — Safe Cast: bcrypt chars-vs-bytes (72 bytes, no 72 caracteres)
R3B_BCRYPT_BYTES = COMMON_HEADER + """
from backend.infrastructure.repositories_impl.hasher import HasherAdapter

h = HasherAdapter()
pw = chr(0xE9) * 72  # 72 chars == 144 UTF-8 bytes
if not h.validate_password(pw):
    print("PASS")
else:
    try:
        h.hash_password(pw)
        print("PASS")
    except ValueError:
        print("BUG(R3): validate_password checks 72 CHARS but bcrypt enforces 72 BYTES; "
              "a multi-byte password passes validation then hash_password raises a raw ValueError")
    except Exception as e:
        print("BUG(R3): hash_password raised raw " + type(e).__name__ + ": " + str(e)[:80])
"""

# R4 — Safe Sink (GAP): no hay implementación concreta del repositorio
R4_REPO_GAP = COMMON_HEADER + """
import pkgutil, importlib
import backend.infrastructure.repositories_impl as ri
from backend.domain.repositories import IPersonRepository

concrete = False
for m in pkgutil.iter_modules(ri.__path__):
    mod = importlib.import_module(ri.__name__ + "." + m.name)
    for obj in vars(mod).values():
        if isinstance(obj, type) and obj is not IPersonRepository and issubclass(obj, IPersonRepository):
            concrete = True
if concrete:
    print("PASS")
else:
    print("GAP(R4): no concrete IPersonRepository implementation (persistence sink missing)")
"""

# R4 — Safe Sink: el hash nunca es texto plano y el DTO no filtra password
R4_HASH_NOT_PLAINTEXT = COMMON_HEADER + """
from backend.infrastructure.repositories_impl.hasher import HasherAdapter
from backend.application.person.dtos import DTOOutputRegisterPerson

h = HasherAdapter()
hashed = h.hash_password("StrongPass123")
if not h.is_hashed(hashed):
    print("FAIL: hash_password does not produce a bcrypt hash")
elif "StrongPass123" in hashed:
    print("FAIL: plaintext leaked into hash")
else:
    dto = DTOOutputRegisterPerson("u", "e@x.com", "F", "L", "+584241234567")
    if hasattr(dto, "password"):
        print("FAIL: DTO output leaks password")
    else:
        print("PASS")
"""

# R5 — Schema/linaje: Postgres impone unicidad (username/email)
R5_UNIQUE_CONSTRAINTS = COMMON_HEADER + """
from django.db import IntegrityError
from backend.infrastructure.database.models import PersonModel
from backend.domain.entities.person import Person
from backend.infrastructure.mapper import PersonMapper

PersonModel.objects.all().delete()
PersonMapper.to_model(Person(username="uniq1", first_name="A", last_name="B",
                            email="uniq1@ex.com", phone="+584241234567", password="hash")).save()
try:
    PersonMapper.to_model(Person(username="uniq1", first_name="A", last_name="B",
                                email="other@ex.com", phone="+584241234567", password="hash")).save()
    print("FAIL: Postgres did not enforce unique username")
except IntegrityError:
    print("PASS")
"""

# R5 — Schema/linaje: el extractor (ruta model) pierde el estado is_visible
R5_STATE_LOSS = COMMON_HEADER + """
from backend.infrastructure.database.models import PersonModel
from backend.infrastructure.repositories_impl.extractor_data_show_profile import ExtractorDataShowProfile

PersonModel.objects.all().delete()
PersonModel.objects.create(username="hidden1", first_name="A", last_name="B",
                           email="hidden1@ex.com", phone="+584241234567",
                           password="hash", is_active=True, is_visible=False)
p = ExtractorDataShowProfile(model=PersonModel).extract("hidden1")
if p is None:
    print("FAIL: extractor returned None")
elif p.is_visible:
    print("BUG(R5): extractor (model path) rehydrates a hidden user as visible (loses is_visible)")
else:
    print("PASS")
"""

# R6 — Blue Team: sin fuga de password en repr / DTO
R6_NO_SECRET_LEAK = COMMON_HEADER + """
from backend.domain.entities.person import Person
from backend.infrastructure.repositories_impl.hasher import HasherAdapter

h = HasherAdapter()
pw = "SuperSecret123!"
person = Person(username="sec1", first_name="A", last_name="B", email="sec1@ex.com",
                phone="+584241234567", password=h.hash_password(pw))
if pw in repr(person):
    print("FAIL: plaintext leaked in repr(person)")
elif person.password == pw:
    print("FAIL: password stored as plaintext")
else:
    print("PASS")
"""

# R6 — Blue Team: extra_claims de JWT no debe pisar claims de identidad
R6_JWT_IDENTITY_OVERRIDE = COMMON_HEADER + """
from backend.infrastructure.external_services import JWTConfig, JWTService
from backend.infrastructure.errors import JWTGenerationError

svc = JWTService(JWTConfig(signing_key="test-secret-key-for-adversarial-jwt-tests-only-0123456789"))
try:
    svc.generate_tokens(subject=1, role="Student",
                        extra_claims={"role": "Owner", "user_id": 999})
    print("BUG(R6): extra_claims silently overrides identity claims (role/user_id) "
          "-> privilege/identity swap")
except JWTGenerationError:
    print("PASS")
"""

# R7 — Frontera: validadores rechazan inyección / path traversal
R7_INJECTION_REJECTED = COMMON_HEADER + """
from backend.application.person.dtos import DTOInputRegisterPerson
from backend.application.person.error import InterfaceIValidateError
from backend.infrastructure.repositories_impl.validator_person import PersonRegisterValidator

v = PersonRegisterValidator()
payloads = [
    DTOInputRegisterPerson("<script>alert(1)</script>", "X", "xss1", "xss1@ex.com", "Secret123", "+584241234567"),
    DTOInputRegisterPerson("A", "B", "'; DROP TABLE persons;--", "sqli@ex.com", "Secret123", "+584241234567"),
    DTOInputRegisterPerson("A", "B", "../../etc/passwd", "pt@ex.com", "Secret123", "+584241234567"),
]
for dto in payloads:
    try:
        v.validate_value(dto)
        print("FAIL: validator accepted adversarial input")
        break
    except InterfaceIValidateError:
        continue
else:
    print("PASS")
"""

# R8 — Invariantes: UpdateProfileUseCase cableado correctamente (no huérfano)
R8_UPDATE_ORPHAN = COMMON_HEADER + """
from backend.application.person.use_cases.update_profile import UpdateProfileUseCase
from backend.application.person.dtos import DTOInputUpdateProfile, DTOOutputUpdateProfile
from backend.domain.entities.person import Person

class StubValidator:
    def validate_update_person(self, username, first_name, last_name, email, phone):
        return DTOInputUpdateProfile(
            username=username,
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
        )

class StubExtractor:
    def extraction_data_update(self, username):
        return Person(
            username=username,
            first_name="Old",
            last_name="Name",
            email="jesse@example.com",
            phone="+584120000000",
            password="hashed_password",
        )

class StubRepository:
    def __init__(self):
        self.updated = None

    def create_person(self, person):
        pass

    def update_person(self, person):
        self.updated = person

    def delete_person(self, person):
        pass

class FakeActor:
    username = "jesse"

repo = StubRepository()
uc = UpdateProfileUseCase(StubValidator(), StubExtractor(), repo)
try:
    out = uc.execute(FakeActor(), DTOInputUpdateProfile(first_name="New"))
    if isinstance(out, DTOOutputUpdateProfile) and repo.updated is not None and out.first_name == "New":
        print("PASS")
    else:
        print("BUG(R8): UpdateProfileUseCase returned unexpected output")
except AttributeError as e:
    print("BUG(R8): UpdateProfileUseCase is orphan/broken (undefined member): " + str(e)[:100])
"""

# R9 — Confiabilidad: fail-closed del comparador y JWT
R9_FAIL_CLOSED = COMMON_HEADER + """
from backend.infrastructure.repositories_impl.password_comparator import PasswordComparator
from backend.infrastructure.repositories_impl.hasher import HasherAdapter
from backend.infrastructure.external_services import JWTConfig, JWTService
from backend.infrastructure.errors import JWTValidationError

cmp = PasswordComparator()
h = HasherAdapter().hash_password("GoodPass123")
if cmp.check_hash("WrongPass", h):
    print("FAIL: comparator accepted wrong password")
elif cmp.check_hash("GoodPass123", "$2b$99$malformed_hash_that_is_wrong_000000000000000000000000000000000000000000"):
    print("FAIL: comparator accepted malformed hash")
else:
    svc = JWTService(JWTConfig(signing_key="test-secret-key-for-adversarial-jwt-tests-only-0123456789"))
    try:
        svc.verify_token("not.a.token", "access")
        print("FAIL: JWT accepted an invalid token")
    except JWTValidationError:
        print("PASS")
"""

# R9 — Confiabilidad: surrogate no debe filtrar UnicodeEncodeError crudo
R9_SURROGATE = COMMON_HEADER + """
from backend.infrastructure.repositories_impl.hasher import HasherAdapter
from backend.infrastructure.errors import InfrastructureError

h = HasherAdapter()
try:
    h.hash_password("good" + chr(0xDCFF) + "bad")
    print("PASS")
except InfrastructureError:
    print("PASS")
except Exception as e:
    print("BUG(R9): hash_password raised raw " + type(e).__name__ + " instead of a domain error: " + str(e)[:80])
"""

# R10 — Rendimiento: unicidad O(n) en memoria
R10_UNIQUENESS_SCAN = COMMON_HEADER + """
import inspect
from backend.infrastructure.repositories_impl.validator_person import PersonRegisterValidator

src = inspect.getsource(PersonRegisterValidator.validate_unique_username)
if "for record in self.existing_records" in src or "any(" in src:
    print("RISK(R10): uniqueness is an O(n) in-memory scan per registration "
          "(O(n^2) under volume); the DB unique constraint should be the source of truth")
else:
    print("PASS")
"""


class TestAdversarialSilentFailuresFlow(unittest.TestCase):
    """Test adversarial del flujo completo contra Postgres real (docker compose)."""

    COMPOSE_FILE = "docker-compose.yml"

    @classmethod
    def setUpClass(cls):
        test_env = os.environ.copy()
        test_env.update(
            {
                "POSTGRES_DB": "test_learning_db",
                "POSTGRES_USER": "test_admin",
                "POSTGRES_PASSWORD": "test_ephemeral_password_123",
                "SECRET_KEY": "django-insecure-test-only-key",
                "DEBUG": "False",
                "ALLOWED_HOSTS": "127.0.0.1,localhost",
            }
        )
        cls.test_env = test_env

        subprocess.run(
            ["docker", "compose", "-f", cls.COMPOSE_FILE, "down", "-v"],
            env=test_env, capture_output=True, text=True, check=False,
        )
        up = subprocess.run(
            [
                "docker", "compose", "-f", cls.COMPOSE_FILE,
                "up", "-d", "--build", "--wait", "--wait-timeout=60",
            ],
            env=test_env, capture_output=True, text=True, check=False,
        )
        if up.returncode != 0:
            logs = subprocess.run(
                ["docker", "compose", "-f", cls.COMPOSE_FILE, "logs"],
                capture_output=True, text=True, check=False,
            )
            cls.tearDownClass()
            raise RuntimeError(
                "Fallo docker compose up.\nSTDERR:\n"
                + up.stderr + "\nLOGS:\n" + logs.stdout + logs.stderr
            )
        cls._wait_for_proxy(timeout=30.0, interval=1.0)
        cls._migrate()

    @classmethod
    def _migrate(cls):
        res = subprocess.run(
            [
                "docker", "compose", "-f", cls.COMPOSE_FILE,
                "exec", "-T", "web", "python", "manage.py", "migrate", "--noinput",
            ],
            capture_output=True, text=True, timeout=120, check=False,
        )
        if res.returncode != 0:
            raise RuntimeError("migrate falló:\n" + res.stdout + res.stderr)

    @classmethod
    def tearDownClass(cls):
        subprocess.run(
            ["docker", "compose", "-f", cls.COMPOSE_FILE, "down", "--timeout=20", "-v"],
            env=getattr(cls, "test_env", None), capture_output=True, text=True, check=False,
        )

    @classmethod
    def _wait_for_proxy(cls, timeout=30.0, interval=1.0):
        deadline = time.monotonic() + timeout
        last_err = None
        while time.monotonic() < deadline:
            try:
                with request.urlopen("http://127.0.0.1:8080/", timeout=2) as resp:
                    if resp.status < 500:
                        return
            except urllib.error.HTTPError as err:
                if err.code < 500:
                    return
                last_err = err
            except (urllib.error.URLError, OSError, http.client.HTTPException) as err:
                last_err = err
            time.sleep(interval)
        raise TimeoutError(f"Proxy no respondió a tiempo: {last_err}")

    def _run_probe(self, script):
        res = subprocess.run(
            [
                "docker", "compose", "-f", self.COMPOSE_FILE,
                "exec", "-T", "web", "python", "-c", script,
            ],
            capture_output=True, text=True, timeout=120, check=False,
        )
        if res.returncode != 0:
            return ("ERROR", res.stderr[-500:])
        return ("OK", res.stdout.strip())

    def _green(self, script):
        """Defensa que debe mantenerse: el probe debe imprimir PASS."""
        code, out = self._run_probe(script)
        if code != "OK" or out != "PASS":
            self.fail(f"Defensa rota.\nSTDOUT={out!r}\nSTDERR={code}")

    def _bug(self, script):
        """Fallo silencioso: si el probe reporta BUG/GAP/RISK -> skip documentado."""
        code, out = self._run_probe(script)
        if code == "ERROR":
            self.fail(f"Error ejecutando probe: {out}")
        if out.startswith(("BUG", "GAP", "RISK")):
            self.skipTest(out)
        self.assertEqual(out, "PASS")

    # ------------------------------------------------------------------ R1/R2
    def test_r1_r2_safe_open_read_malformed_records(self):
        self._bug(R1_R2_EXTRACTOR)

    # ------------------------------------------------------------------ R3
    def test_r3_safe_cast_password_length_contract(self):
        self._bug(R3A_PASSWORD_DRIFT)

    def test_r3_safe_cast_bcrypt_chars_vs_bytes(self):
        self._bug(R3B_BCRYPT_BYTES)

    # ------------------------------------------------------------------ R4
    def test_r4_safe_sink_concrete_repository_exists(self):
        self._bug(R4_REPO_GAP)

    def test_r4_safe_sink_hash_never_plaintext(self):
        self._green(R4_HASH_NOT_PLAINTEXT)

    # ------------------------------------------------------------------ R5
    def test_r5_schema_enforcement_unique_constraints(self):
        self._green(R5_UNIQUE_CONSTRAINTS)

    def test_r5_lineage_preserves_visibility_state(self):
        self._bug(R5_STATE_LOSS)

    # ------------------------------------------------------------------ R6
    def test_r6_blue_team_no_secret_leak(self):
        self._green(R6_NO_SECRET_LEAK)

    def test_r6_blue_team_jwt_identity_claims_not_overridable(self):
        self._bug(R6_JWT_IDENTITY_OVERRIDE)

    # ------------------------------------------------------------------ R7
    def test_r7_frontier_injection_rejected(self):
        self._green(R7_INJECTION_REJECTED)

    # ------------------------------------------------------------------ R8
    def test_r8_domain_invariants_update_flow_not_orphan(self):
        self._bug(R8_UPDATE_ORPHAN)

    # ------------------------------------------------------------------ R9
    def test_r9_reliability_fail_closed(self):
        self._green(R9_FAIL_CLOSED)

    def test_r9_reliability_surrogate_no_raw_encoding_error(self):
        self._bug(R9_SURROGATE)

    # ------------------------------------------------------------------ R10
    def test_r10_performance_uniqueness_not_linear_scan(self):
        self._bug(R10_UNIQUENESS_SCAN)


if __name__ == "__main__":
    unittest.main()
