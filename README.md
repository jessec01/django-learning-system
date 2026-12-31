# django-learning-system

![Python](https://img.shields.io/badge/python-3.12-blue.svg)
![Django](https://img.shields.io/badge/django-6.1-green.svg)
![DRF](https://img.shields.io/badge/DRF-3.18-red.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

Plataforma de aprendizaje técnico inspirada en LearnOpenGL y Platzi, enfocada en gestión de usuarios, autenticación JWT y control de acceso por roles jerárquicos (RBAC). Construida en Python/Django bajo **Clean Architecture**, pruebas unitarias, de integración y suites adversariales.

---

## Tabla de Contenidos
1. [Arquitectura del Proyecto](#arquitectura-del-proyecto)
2. [Tecnologías](#tecnologías)
3. [Estado Actual](#estado-actual)
4. [Endpoints del API](#endpoints-del-api)
5. [Ejecución con Docker](#ejecución-con-docker)
6. [Desarrollo Local y Testing](#desarrollo-local-y-testing)
7. [Licencia](#licencia)

---

## Arquitectura del Proyecto

El backend en `src/backend/` está dividido en 4 capas con aislamiento estricto (verificado automáticamente por `tests/unit/architecture/test_clean_architecture.py`):

```text
src/
├── backend/
│   ├── domain/           # Python puro: entidades (Person), Value Objects, roles/permisos, AuthorizeDomainService y errores
│   ├── application/      # Casos de uso, DTOs e interfaces (Protocols)
│   ├── infrastructure/   # Django ORM, migraciones, mappers, repositorios concretos, JWTService, container DI y Granian
│   └── presentation/     # DRF APIViews, rutas explícitas, autenticación Bearer y manejador centralizado de excepciones
└── frontend/             # UI estática (register.html, CSS/JS con fetch a /api/v1 y modo demo)
```

### Flujo de errores en HTTP
Las capas internas (`domain`, `application`, `infrastructure`) propagan sus excepciones hacia `presentation`, donde `custom_exception_handler` las agrupa por jerarquía:
- `200 OK`: operación exitosa.
- `400 Bad Request`: errores de cliente / reglas de negocio (`DomainError`, `UseCaseError`, `InterfacesError`).
- `401 Unauthorized`: token JWT ausente, inválido o expirado (`JWTValidationError`, `JWTExpiredError`).
- `503 Service Unavailable`: errores de infraestructura (`InfrastructureError`, `DatabaseError`) o fallos inesperados.

---

## Tecnologías

- **Lenguaje y Gestor:** Python 3.12, `uv` (`pyproject.toml` + `uv.lock`)
- **Backend Web:** Django 6.1, Django REST Framework, `djangorestframework-simplejwt`, PyJWT, Granian (WSGI)
- **Validación y Seguridad:** Pydantic v2, `bcrypt`
- **Base de Datos y Proxy:** PostgreSQL 15, Nginx (`nginx.conf`)
- **Contenedores y CI/CD:** Docker, Docker Compose, GitHub Actions (`.github/workflows/ci.yml`), Hadolint

---

## Estado Actual

- [x] **Dominio:** Entidad `Person` (`is_active`, `is_visible`), `ValueObjectPerson`, jerarquía RBAC (`OWNER`, `SUPERADMIN`, `ADMIN`, `TEACHER`, `STUDENT`) y `AuthorizeDomainService`.
- [x] **Aplicación:** Casos de uso de registro, login, consulta/edición de perfil propio y gestión de personas por privilegios.
- [x] **Infraestructura:** Modelos ORM acoplados al dominio con *seeding* idempotente en migraciones (`0001_initial`, `0002_seed_domain_roles_and_permissions`), `PersonMapper`, `PostgresPersonRepository`, `JWTService`, `ServerConfig` y `container.py`.
- [x] **Presentación:** Endpoints REST con DRF (`APIView` + `path()` explícito), autenticación JWT y manejo centralizado de excepciones.
- [x] **Contenerización y CI:** Imagen Docker no-root (`UID 10001`), red interna aislada (`backend_net`) para `web` y `db`, proxy Nginx en `127.0.0.1:8080` y pipeline CI/CD.
- [ ] **Frontend completo:** Vista `register.html` implementada; vistas adicionales (login/perfil/panel) en progreso.

---

## Endpoints del API

Base URL local (vía proxy Nginx): `http://127.0.0.1:8080`

| Método | Ruta | Descripción | Auth |
|---|---|---|---|
| `GET` | `/` | Información general del servicio | No |
| `GET` | `/api/v1/health` | Estado del servidor y conectividad PostgreSQL | No |
| `POST` | `/api/v1/auth/register` | Registro de usuario | No |
| `POST` | `/api/v1/auth/login` | Autenticación y emisión de tokens JWT (`access` / `refresh`) | No |
| `GET` | `/api/v1/profile` | Consultar perfil propio | Bearer JWT |
| `PATCH` | `/api/v1/profile` | Actualizar perfil propio | Bearer JWT |
| `GET` | `/api/v1/persons` | Listar personas visibles según jerarquía | Bearer JWT |
| `GET` | `/api/v1/persons/<username>` | Detalle de persona según jerarquía | Bearer JWT |
| `PATCH` | `/api/v1/persons/<username>` | Actualizar persona según jerarquía | Bearer JWT |
| `DELETE` | `/api/v1/persons/<username>` | Desactivar (*soft-delete*) persona según jerarquía | Bearer JWT |

---

## Ejecución con Docker

1. Crea un archivo `.env` en la raíz del proyecto con las variables mínimas:
   ```env
   POSTGRES_DB=example_db
   POSTGRES_USER=example_user
   POSTGRES_PASSWORD=example_password
   SECRET_KEY=example_secret_key
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1
   ```

2. Compila y levanta todo el stack (`db`, `web` y `proxy`):
   ```bash
   docker compose up -d --build
   ```

3. Recompilar solo el backend (`web`) en caliente sin reiniciar `db`:
   ```bash
   docker compose up -d --build --no-deps web
   ```

4. Verificar estado y salud:
   ```bash
   docker compose ps
   curl http://127.0.0.1:8080/api/v1/health
   ```

---

## Desarrollo Local y Testing

### Configurar entorno virtual con `uv`
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install uv
uv sync --frozen --no-install-project
```

### Ejecutar suites de pruebas
```bash
# Pruebas unitarias (arquitectura, dominio, aplicación, infraestructura, presentación)
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests/unit -t . -p "test_*.py" -v

# Pruebas de integración y E2E (incluye pruebas contra Docker Compose / PostgreSQL)
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests/integration -t . -p "test_*.py" -v

# Meta-validador inverso
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests/test_inverso -t . -p "test_*.py" -v
```

---

## Licencia

Distribuido bajo la licencia especificada en [LICENSE](LICENSE).
