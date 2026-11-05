 
 # ABM de Variables

Registro de decisiones e implementación del ABM sobre `dbo.variable`.

## Decisiones acordadas

- Campos: `id_variable`, `sistema`, `prioridad`, `nombre_variable`, `unidad`, `tipo_dato`, `fuente`, `activo`.
- Alta: `id_variable` lo genera el backend (siguiente `V##`, ej. V45), dentro de una transacción con `UPDLOCK, HOLDLOCK` para ser seguro ante concurrencia.
- Modificación (`PUT`): no cambia `id_variable`.
- Baja **lógica** (`activo = 0`); nunca `DELETE` físico. Existe reactivación.
- Consultas parametrizadas; `.env` no se commitea.

## Endpoints (`/variables`)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/variables?incluir_inactivas=false` | Lista solo activas por defecto |
| GET | `/variables/{id}` | Detalle (404 si no existe) |
| POST | `/variables` | Alta (201). 409 si el nombre ya existe en el sistema |
| PUT | `/variables/{id}` | Modificación completa (409 si duplica nombre) |
| POST | `/variables/{id}/desactivar` | Baja lógica (409 si la usan reglas activas) |
| POST | `/variables/{id}/reactivar` | Reactivación |

## Validaciones (Pydantic, `backend/app/schemas/variables.py`)

- Obligatorios: `sistema`, `prioridad`, `nombre_variable`, `tipo_dato`, `fuente`. `unidad` es opcional (hay 3 variables existentes sin unidad).
- `sistema` ∈ {PCP, BES, **AIB**}. Se agregó AIB porque la base ya tiene 12 variables AIB; con solo PCP/BES no se podrían editar. **Confirmar con el equipo.**
- `prioridad` entre 1 y 3.
- `nombre_variable` único por `sistema` (409), considerando también las inactivas.

## Baja lógica y reglas

Esquema real inspeccionado: `dbo.regla` no tiene `variables_involucradas`; la relación está en `dbo.condicion_regla` (`id_variable`, `id_variable_setpoint`, FK lógica a `regla.id_regla`).
Al desactivar, se busca si alguna condición de una regla con `estado = 'ACTIVA'` usa la variable; si es así responde 409: *"…está usada por reglas activas (R01…). Primero desactive esas reglas."*
Hoy las 19 reglas están en `BORRADOR`, por lo que el chequeo nunca bloquea todavía (probado con una transacción revertida). El valor de estado "activa" es la constante `ESTADO_REGLA_ACTIVA` en `routers/variables.py`; **ajustarla cuando se defina el ciclo de vida de las reglas**.

## Cambio en la base de datos

`dbo.variable` **no tenía columna `activo`** (el GET original fallaba). La columna `disponible` es otra cosa (disponibilidad del dato, 13 en falso), por eso no se reutilizó. Se aplicó `backend/sql/001_variable_activo.sql` (`activo BIT NOT NULL DEFAULT 1`, idempotente). Debe ejecutarse en cualquier otro ambiente.

## CORS y frontend

- `main.py` permite orígenes `localhost`/`127.0.0.1` en puertos 5173 y 3000.
- `frontend/src/pages/Variables.jsx`: listado, checkbox "incluir inactivas", alta, edición y desactivar/reactivar. URL de API por `VITE_API_URL` (default `http://localhost:8000`). El frontend aún no tiene `package.json`/`App.jsx` configurados (vacíos), por lo que **no pudo ejecutarse**.

## Estado y pendientes

- Backend probado: listado, detalle, alta (V45), duplicado 409, validaciones 422, PUT, desactivar, reactivar, CORS. El registro de prueba fue eliminado.
- Pendiente: Reglas, Condiciones y Acciones siguen vacíos (routers sin implementar).
- Pendiente: armar el proyecto React (Vite, `package.json`, `App.jsx`, routing) y probar la pantalla.
- Pendiente: confirmar AIB y el estado "activa" de reglas.
- Pendiente: tests automáticos y editar campos no cubiertos (`valor_maximo`, `valor_minimo`, `frecuencia`, etc.).
