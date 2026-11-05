# ABM de Reglas

Registro de implementación del ABM sobre `dbo.regla` (Reglas; Condiciones y Acciones están en `ABM_Condiciones_Acciones.md`). Frontend en `frontend/src/pages/Reglas.jsx` y `DetalleRegla.jsx` (alta, edición y baja/reactivación de condiciones y acciones dentro del detalle de cada regla; probado manualmente en el navegador).

## Decisiones

- Campos editables: `codigo_regla`, `nombre`, `descripcion`, `sistema`, `categoria`, `tipo_regla`, `condicion_texto`, `ventana_texto` (en la BD se llama `ventana_texto`, no `ventana_temporal`), `accion_recomendada`. `estado` se maneja solo por endpoints de estado.
- **No se agregaron columnas**: la baja lógica usa el campo `estado` existente. Ciclo de vida: `BORRADOR` → `ACTIVA` → `INACTIVA`. Nunca hay `DELETE` físico (además `alerta_generada` referencia `regla` por FK).
- Alta: `id_regla` lo genera el backend (siguiente `R##`, ej. R20) con `UPDLOCK, HOLDLOCK`; la regla nace en `BORRADOR`. Si no se envía `codigo_regla`, se usa el `id_regla`.
- Modificación (`PUT`): no cambia `id_regla` ni `estado`.
- `reactivar` devuelve la regla a `BORRADOR` (no a `ACTIVA`): obliga a una activación explícita tras revisarla. Decisión razonable, ajustable.
- Consultas parametrizadas.

## Endpoints (`/reglas`)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/reglas?estado=&incluir_inactivas=false` | Por defecto excluye `INACTIVA`. `estado=` filtra por un estado exacto (422 si no es válido) |
| GET | `/reglas/{id}` | Detalle (404) |
| POST | `/reglas` | Alta (201, estado `BORRADOR`) |
| PUT | `/reglas/{id}` | Modificación |
| POST | `/reglas/{id}/activar` | `BORRADOR` → `ACTIVA` (409 si el estado no corresponde) |
| POST | `/reglas/{id}/desactivar` | `BORRADOR`/`ACTIVA` → `INACTIVA` (baja lógica) |
| POST | `/reglas/{id}/reactivar` | `INACTIVA` → `BORRADOR` |

## Validaciones (`backend/app/schemas/reglas.py`)

- Obligatorios: `nombre`, `sistema`, `categoria`, `tipo_regla`.
- `sistema` ∈ {PCP, BES, AIB, TODOS} (valores existentes en la BD).
- `tipo_regla` ∈ {Simple, Compuesta}. `categoria` es texto libre (hoy: Calidad de datos, Comunicación, Control, Diagnóstico, Operación).
- Unicidad (409): `codigo_regla` global y `nombre` por `sistema`.

## Relación con Variables

Al activar/desactivar una regla cambia lo que ve el chequeo de baja de variables (`estado = 'ACTIVA'`, ver `ABM_Variables.md`): ahora ese estado ya es alcanzable desde la API.

## Pruebas

Probado contra la BD real: listado, filtros, detalle, 404, alta (R20), duplicados 409, validaciones 422, PUT, transiciones válidas e inválidas. El registro de prueba fue eliminado (quedan 19 reglas, todas `BORRADOR`).

## Pendientes

- `id_version_regla` (hash de contenido) no se calcula ni actualiza al crear/editar; ver `docs/Pendiente_id_version_regla.md` (qué consultar del script original).
- Activar una regla no valida que tenga condiciones/acciones (a definir cuando se haga el ABM de Condiciones y Acciones).
- ¿Permitir editar reglas `ACTIVA`? Hoy se permite.
- Tests automáticos: ver `backend/tests` (se ejecutan con `python -m pytest backend/tests` desde la raíz; requieren `pytest` y `httpx2`).
