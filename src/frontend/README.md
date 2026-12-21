# Frontend estático

Frontend sin frameworks ni bundlers: HTML5 autónomo + JS vanilla + un único CSS
compilado desde Tailwind. Auditable línea por línea, carga instantánea y bajo
consumo.

## Estructura

```text
src/frontend/
├── css/style.css          # Único CSS servido (salida compilada de build/input.css)
├── js/
│   ├── core/
│   │   ├── app.js         # Bootstrap global: estado UI, toasts, detección ?demo
│   │   ├── api.js         # Contrato único de Fetch + errores HTTP + adapter intercambiable
│   │   └── events.js      # Bus de eventos nativo (EventTarget / CustomEvent)
│   └── views/register.js  # Lógica interactiva exclusiva de register.html
├── register.html          # Registro de usuario (primera plantilla)
├── build/                 # Fuente de Tailwind + script de compilación (no se sirve)
└── demo/                  # Arranque de plantillas sin backend (prueba visual)
```

## Build del CSS

```bash
cd src/frontend
build/build.sh
```

Compila `build/input.css` → `css/style.css` (minificado) con el CLI standalone
de Tailwind (no requiere Node). Los tokens de diseño viven en el bloque
`@theme` de `build/input.css`.

## Demo (sin backend)

```bash
cd src/frontend
python3 demo/serve.py
```

Ver `demo/README.md` para los escenarios simulados.

## Contrato de API (preparado)

`js/core/api.js` concentra todo el tráfico. Rutas preparadas para la futura capa
`presentation/` del backend:

| Caso de uso | Método / ruta |
|---|---|
| Registro | `POST /api/v1/auth/register` |
| Login | `POST /api/v1/auth/login` |
| Perfil | `GET /api/v1/profile` |
| Actualizar perfil | `PATCH /api/v1/profile` |

La base URL se configura con `window.API_BASE_URL` (por defecto `/api/v1`).

## Convenciones

- **Código y comentarios en inglés**; todo texto visible al usuario, en español.
- **Prohibido** modificar o añadir nada en `src/backend/` (en especial
  `domain/` y `application/`).
- Una plantilla HTML por vista, autónoma y sin parciales mágicos.
- No introducir frameworks ni bundlers.
