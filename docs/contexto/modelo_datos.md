# Modelo de datos

Base SQL Server (`Wellix_dv`, esquema `dbo`). Los conteos son del 05/11/2026.

```mermaid
erDiagram
    variable ||--o{ condicion_regla : "id_variable"
    regla ||--o{ condicion_regla : "id_regla"
    regla ||--o{ accion_regla : "id_regla"
```

La relación se valida desde el backend; no hay claves foráneas en la base. `regla_snapshot` no tiene relación con las demás.

## `dbo.variable` (44 filas)

`id_variable` (`V##`), `sistema` (PCP, BES, AIB), `nombre_variable`, `unidad`, `prioridad` (1 a 3), `valor_maximo`, `valor_minimo`, `tipo_dato`, `fuente`, `disponible`, `frecuencia`, `agrupacion`, `detalle`, `disponibilidad`, `activo`.

Hoy el ABM edita: sistema, prioridad, nombre, unidad, tipo de dato y fuente. No edita `valor_maximo`, `valor_minimo`, `frecuencia`, `agrupacion`, `detalle`, `disponible` ni `disponibilidad`.

Reglas del ABM: el nombre es único por sistema. No se puede dar de baja una variable usada por una regla activa.

## `dbo.regla` (20 filas)

`id_regla` (`R##`), `codigo_regla` (igual al ID), `nombre`, `descripcion`, `sistema` (PCP, BES, AIB, TODOS), `categoria`, `tipo_regla` (Simple, Compuesta), `condicion_texto`, `ventana_texto`, `accion_recomendada`, `estado`, `id_version_regla`.

Estados: `BORRADOR` (al crear) → `ACTIVA` → `INACTIVA`. Al reactivar vuelve a `BORRADOR`.
Transiciones: activar (desde BORRADOR), desactivar (desde BORRADOR o ACTIVA), reactivar (desde INACTIVA).

`id_version_regla` lo carga un proceso externo: el ABM no lo calcula. Ver `docs/Pendiente_id_version_regla.md`.

## `dbo.condicion_regla` (50 filas)

`id_cond` (entero consecutivo), `id_regla`, `orden`, `id_variable` (o el comodín `TODAS`), `nombre_variable`, `tipo_condicion`, `direccion`, `operador`, `ventana_min`, `tipo_ventana`, `operador_logico`, `valor_umbral`, `pct_cambio`, `pct_setpoint`, `pct_tolerancia`, `id_variable_setpoint`, `ventana_referencia_min`, `ventana_texto`, `activo`.

Valores permitidos (según los datos existentes):
- `tipo_condicion`: CONGELADA, DESVIACION, ESTABILIDAD, FLUCTUACION, PCT_SETPOINT, SIN_DATOS, TASA_CAMBIO, UMBRAL.
- `direccion`: BAJA, BAJA/ESTABLE, CUALQUIERA, ESTABLE, FLUCTUA, SUBE, SUBE/ESTABLE.
- `operador`: <, <=, >, >=, ==, < O >.
- `tipo_ventana`: DENTRO_DE, INSTANTANEA, SOSTENIDA.
- `operador_logico`: Y, O.

El `orden` no puede repetirse entre condiciones activas de la misma regla.

## `dbo.accion_regla` (19 filas)

`id_accion` (`A##`), `id_regla`, `tipo_accion` (hoy solo ALERTA), `severidad` (ALTA, MEDIA, BAJA), `canal_notificacion`, `destinatario`, `activo`.

## `dbo.regla_snapshot` (9 filas)

`ref_snapshot` (`snapshot:<16 hex>`), `fecha`, `contenido` (JSON del conjunto completo de reglas con sus condiciones y acciones, más `parametros`). Lo genera un proceso externo; el ABM no lo toca.
