# Pendiente: cálculo de `id_version_regla` y `regla_snapshot`

Estado: **no implementado en el ABM**. Hay que consultar al autor del proceso original (motor de reglas / ML) antes de tocarlo.

## Qué se encontró en la BD (Wellix_dv, 05/11/2026)

- `dbo.regla.id_version_regla` (`nvarchar(64)`): todas las reglas tienen un valor de 64 caracteres hexadecimales (parece SHA-256), cargado por un proceso externo. El ABM no lo calcula ni lo actualiza al crear o editar una regla.
- `dbo.regla_snapshot` (`ref_snapshot`, `fecha`, `contenido`): 9 filas, sin claves foráneas.
  - `ref_snapshot` tiene la forma `snapshot:<16 hex>`.
  - `contenido` es un JSON del **conjunto completo de reglas**: `{"reglas": [{"regla": {...}, "condiciones": [...], "acciones": [...]}], "parametros": {"defaults": {...}, "evaluacion": {...}}}`.
  - El objeto `regla` dentro del JSON incluye el campo `id_version_regla`.
- El hash de cada regla **no coincide** con ninguna `ref_snapshot`, y `ref_snapshot` tampoco es el SHA-256 del `contenido`.
- Hay 20 reglas y 19 hashes distintos (dos reglas comparten hash).

## Qué hay que ver en el script original

1. **Dónde está** el script o proceso que calcula `id_version_regla` y que genera los snapshots (ML, motor de evaluación, ETL, notebook).
2. **Fórmula del hash por regla**:
   - ¿Qué algoritmo es? (SHA-256 aparente.)
   - ¿Qué campos entran? ¿Solo los de `dbo.regla`, o también sus condiciones y acciones (y cuáles: solo activas)?
   - ¿Cómo se serializa antes de hashear (JSON con claves ordenadas, separadores, orden de las listas, codificación, normalización de espacios y de NULL)?
   - ¿Entra el campo `estado`? ¿Y `id_version_regla` mismo (se excluye)?
   - ¿Por qué dos reglas comparten hash? ¿Es esperado?
3. **Fórmula de `ref_snapshot`**: qué se hashea para obtener los 16 caracteres.
4. **Cuándo se genera un snapshot**: ¿en cada ejecución del motor, al activar reglas, manual?
5. **Quién consume `id_version_regla` y `regla_snapshot`**: ¿el motor de alertas, el modelo, reportes? ¿Se guarda la versión junto a cada alerta para trazabilidad?
6. **Qué debe hacer el ABM**: recalcular el hash al crear o editar una regla; invalidarlo cuando cambian condiciones o acciones; generar un snapshot al activar. O dejarlo a cargo del proceso externo.
7. **Reglas ACTIVA**: si el hash identifica una versión usada en producción, definir si se permite editarlas (hoy el ABM de reglas lo permite; condiciones y acciones se bloquean).

## Riesgo

Si el ABM recalcula con una fórmula distinta a la original, los hashes quedan inconsistentes con los snapshots y con lo que ya consumen otros procesos. Por eso conviene copiar la fórmula exacta y validar que reproduce los 20 hashes actuales antes de implementarla.
