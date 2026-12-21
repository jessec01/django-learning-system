# Demo — prueba visual sin backend

Esta carpeta permite arrancar las plantillas del frontend **sin** depender del
servidor Django ni de la conexión `presentation/` del backend. Sirve para iterar
rápido sobre la UI.

## Arrancar

```bash
cd src/frontend
python3 demo/serve.py
```

Luego abre:

- `http://127.0.0.1:8001/register.html` — conexión "real" (apunta a `/api/v1`;
  como el backend aún no expone el endpoint, el envío falla con un toast de error).
- `http://127.0.0.1:8001/register.html?demo` — conexión simulada.

> El parámetro `?demo` hace que `js/core/app.js` cargue `demo/api.mock.js`, que
> sustituye el adapter real de `js/core/api.js` por uno en memoria. La plantilla
> de producción no incluye código de demo.

## Escenarios simulados (solo con `?demo`)

| Entrada | Respuesta simulada |
|---|---|
| `username` = `admin` | 409 — "El nombre de usuario ya existe." |
| `email` = `usado@correo.com` | 409 — "El correo electrónico ya está registrado." |
| `username` = `error` | 500 — error interno del servidor |
| cualquier otra entrada válida | 201 — cuenta creada (toast de éxito) |
