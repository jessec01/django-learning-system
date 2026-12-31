# Frontend estático

Frontend sin frameworks ni bundlers: HTML5 autónomo + JS vanilla + un único CSS
compilado desde Tailwind. Auditable línea por línea, carga instantánea y bajo
consumo.

## Vistas

| Vista | Archivo | JS de vista | Acción |
|---|---|---|---|
| Registro | `register.html` | `js/views/register.js` | `POST /api/v1/auth/register` |
| Login | `login.html` | `js/views/login.js` | `POST /api/v1/auth/login` |
| Panel | `index.html` | `js/views/dashboard.js` | `GET /api/v1/profile` |
| Perfil | `profile.html` | `js/views/profile.js` | `GET` + `PATCH /api/v1/profile` |

## Estructura

```text
src/frontend/
├── css/style.css          # único CSS servido (compilado de build/input.css)
├── js/
│   ├── core/
│   │   ├── app.js         # bootstrap, toasts, navbar, guard de auth, demo
│   │   ├── api.js         # contrato Fetch + Authorization header + 401
│   │   ├── events.js      # bus de eventos nativo
│   │   └── session.js     # token + usuario (localStorage)
│   └── views/             # una vista JS por plantilla
├── register.html / login.html / index.html / profile.html
├── build/                 # fuente Tailwind + script de compilación
└── demo/                  # arranque sin backend (prueba visual)
```

## Build del CSS

```bash
cd src/frontend
build/build.sh
```

Compila `build/input.css` → `css/style.css` (minificado) con el CLI standalone
de Tailwind. Los tokens y componentes viven en `build/input.css`.

## Demo (sin backend)

```bash
cd src/frontend
python3 demo/serve.py
```

Ver `demo/README.md` para el flujo y los escenarios simulados.

## Contrato de API (preparado)

`js/core/api.js` concentra todo el tráfico. Rutas preparadas para la futura capa
`presentation/` del backend:

| Caso de uso | Método / ruta |
|---|---|
| Registro | `POST /api/v1/auth/register` |
| Login | `POST /api/v1/auth/login` |
| Perfil | `GET /api/v1/profile` |
| Actualizar perfil | `PATCH /api/v1/profile` |

- Base URL configurable con `window.API_BASE_URL` (por defecto `/api/v1`).
- `api.js` adjunta `Authorization: Bearer <token>` desde `session.js` y ante un
  `401` emite `auth:expired` (redirige a login).

## Autenticación

- `login.js` guarda `access`/`refresh` + usuario en `localStorage` (vía `session.js`).
- `app.js` hace de **guard**: páginas con `data-auth="required"` exigen sesión;
  páginas con `data-auth="guest"` redirigen al panel si ya hay sesión.
- Logout (botón `#logout-btn`) limpia la sesión y vuelve a `login.html`.

## Convenciones

- **Código y comentarios en inglés**; todo texto visible al usuario, en español.
- **Prohibido** modificar o añadir nada en `src/backend/` (en especial
  `domain/` y `application/`).
- Una plantilla HTML por vista, autónoma y sin parciales mágicos.
- No introducir frameworks ni bundlers.
