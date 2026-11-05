# ABM de Condiciones y Acciones

Registro de implementación sobre `dbo.condicion_regla` y `dbo.accion_regla`. Solo backend; sin frontend.

## Endpoints (anidados bajo la regla)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/reglas/{id}/condiciones` | Lista ordenada por `orden` (404 si no existe la regla) |
| GET | `/reglas/{id}/condiciones/{id_cond}` | Detalle |
| POST | `/reglas/{id}/condiciones` | Alta (201) |
| PUT | `/reglas/{id}/condiciones/{id_cond}` | Modificación |
| GET/POST/PUT | `/reglas/{id}/acciones[/{id_accion}]` | Ídem para acciones |

## Decisiones

- `id_cond` no es identity en la BD: se genera `MAX+1` con `UPDLOCK, HOLDLOCK`. `id_accion` se genera como `A##`.
- `id_variable` e `id_variable_setpoint` deben existir (422) y estar activas (409). Se acepta el comodín `TODAS` (ya usado por R01-R03). `nombre_variable` se completa desde `dbo.variable`.
- `orden` único dentro de la regla (409).
- Una regla `ACTIVA` no admite alta ni modificación de condiciones/acciones (409): hay que desactivarla antes.
- Valores válidos tomados de los datos existentes: tipo_condicion (CONGELADA, DESVIACION, ESTABILIDAD, FLUCTUACION, PCT_SETPOINT, SIN_DATOS, TASA_CAMBIO, UMBRAL), dirección, operador, tipo_ventana, operador_logico (Y/O), severidad (ALTA/MEDIA/BAJA), tipo_accion (ALERTA). Se agregaron `<=` y `O` por simetría; **confirmar con el equipo**.
- Consultas parametrizadas.

## Baja lógica individual

La migración `backend/sql/002_condicion_accion_activo.sql` está **aplicada** en Wellix_dv (columna `activo`, default 1). Nunca hay `DELETE` físico.

- `POST /reglas/{id}/condiciones/{id_cond}/desactivar` y `/reactivar`
- `POST /reglas/{id}/acciones/{id_accion}/desactivar` y `/reactivar`
- Los listados devuelven solo ítems activos; `?incluir_inactivas=true` incluye todos. Las respuestas traen el campo `activo`.
- 409 si la regla está ACTIVA (hay que desactivarla antes) o si el ítem ya está en el estado pedido; 404 si no existe.
- Al reactivar una condición se revalida que sus variables estén activas y que el orden no choque con otra condición activa.
- Una condición inactiva ya no cuenta para el orden ni para el bloqueo de baja de variables (el chequeo de variables filtra `activo = 1`).

## Pruebas

Lectura contra la BD real y escrituras dentro de una transacción revertida (alta, orden duplicado, variable inexistente, `TODAS`, PUT, validaciones, bloqueo en regla ACTIVA). Los conteos finales no cambiaron: 19 reglas, 50 condiciones, 19 acciones. Los endpoints de baja individual fueron verificados a mano por el usuario en SQL Server Management Studio (sin pasar por la API); en esta carpeta solo se verificó que importan, que las rutas existen y que los listados con filtro funcionan.

## Pendientes

- Que activar una regla exija al menos una condición y una acción (y que cuenten solo las activas).
- Consistencia de `operador_logico` entre condiciones de una misma regla.
- Tests automáticos en `backend/tests`.

Frontend: implementado en `frontend/src/pages/DetalleRegla.jsx` (se abre con "Ver detalle" en Reglas). Permite alta, edición, desactivar y reactivar; con la regla ACTIVA los botones quedan deshabilitados. Probado manualmente en el navegador.
