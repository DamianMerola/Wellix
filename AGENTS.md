# Instrucciones para agentes y colaboradores

Wellix: aplicación para administrar el motor de reglas (Variables, Reglas, Condiciones y Acciones).
Backend FastAPI + SQL Server (`backend/`), frontend React + Vite (`frontend/`). Repo en Azure DevOps (los PR se crean a mano).

## Comandos

Desde la raíz del repo:

- Backend: `.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8000 --reload`
- Tests: `.\.venv\Scripts\python.exe -m pytest backend/tests` (requiere `pytest` y `httpx2`)
- Frontend (desde `frontend/`): `npm install` la primera vez, luego `npm run dev` o `npm run build`

Más detalle en `README.md`. Si `node` no se reconoce, abrir una terminal nueva.

## Reglas de trabajo

- No hacer commit sin que lo pidan. Mensajes de commit en español.
- Trabajar en local. Push solo al terminar un feature importante y siempre a `develop`.
- `master` es el ambiente productivo: nunca mergear ni pushear a `master` salvo instrucción explícita.
- No versionar `.env`, contraseñas, cadenas de conexión ni datos de la base. Usar los `.env.example`.
- No escribir en la base fuera de los tests (que revierten todo) sin avisar antes.
- Cambios mínimos y enfocados. Si algo del negocio no está claro, preguntar en lugar de suponer.
- Responder en español, de forma breve.
- Antes de dar algo por terminado: correr los tests y, si se tocó el frontend, `npm run build`.

## Convenciones del código

- IDs y códigos los asigna el backend (`V##`, `R##`, `A##`, `id_cond` consecutivo). Nunca se eligen a mano.
- No se borra nada: baja lógica (`activo`, o estado INACTIVA en reglas) con reactivación.
- Una regla ACTIVA no permite modificar sus condiciones ni acciones (409): hay que desactivarla primero.
- Errores de negocio: 409 (conflicto) y 422 (validación), con mensaje en español que se muestra en pantalla.
- Consultas SQL siempre parametrizadas. Las altas usan bloqueos (`UPDLOCK, HOLDLOCK`) para evitar IDs duplicados.
- Tests con la BD configurada pero dentro de una transacción que se revierte (`backend/tests/conftest.py`).
- Configuración por ambiente por variables: `backend/.env` (`CORS_ORIGINS`, conexión) y `VITE_API_URL` en el frontend.

## Dónde mirar

- `docs/contexto/`: modelo de datos, glosario, decisiones y pendientes.
- `docs/ABM_*.md`: detalle de cada ABM. `docs/Despliegue.md`: paso a usuarios reales.
- `docs/Pendiente_id_version_regla.md`: tema abierto, no tocar `id_version_regla` hasta resolverlo.
