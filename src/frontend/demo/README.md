# Demo — prueba visual sin backend

Esta carpeta permite arrancar las plantillas del frontend **sin** depender del
servidor Django. Sirve para iterar rápido sobre la UI y recorrer el flujo
completo (registro → login → panel → perfil).

## Arrancar

```bash
cd src/frontend
python3 demo/serve.py
```

Luego abre (con `?demo` para usar el API simulada):

- `http://127.0.0.1:8001/register.html?demo` — registro
- `http://127.0.0.1:8001/login.html?demo` — login
- `http://127.0.0.1:8001/index.html?demo` — panel (requiere sesión)
- `http://127.0.0.1:8001/profile.html?demo` — perfil (requiere sesión)

> El parámetro `?demo` activa el modo demo una vez y se recuerda por pestaña
> (`sessionStorage`), así que al navegar entre páginas no hace falta repetirlo.
> `js/core/app.js` carga `demo/api.mock.js`, que sustituye el adapter real de
> `js/core/api.js`. Las plantillas de producción no incluyen código de demo.

## Flujo sugerido

1. Regístrate (o salta directo a login).
2. En `login.html`, ingresa cualquier correo válido → se guarda una sesión
   simulada y te redirige al panel.
3. En `profile.html`, pulsa **Editar perfil** y guarda cambios.

## Escenarios simulados (solo con `?demo`)

| Vista | Entrada | Respuesta simulada |
|---|---|---|
| Registro | `username` = `admin` | 409 — "El nombre de usuario ya existe." |
| Registro | `email` = `usado@correo.com` | 409 — "El correo ya está registrado." |
| Registro | `username` = `error` | 500 — error interno |
| Login | `email` = `bloqueado@correo.com` | 401 — credenciales incorrectas |
| Login | `email` = `error@correo.com` | 500 — error interno |
| Perfil | `username` = `admin` al guardar | 409 — nombre de usuario en uso |
| Otros | cualquier entrada válida | éxito |

> Perfil demo fijo: `demo_user` / `Demo User` / `demo@correo.com` /
> `+584241234567`.
