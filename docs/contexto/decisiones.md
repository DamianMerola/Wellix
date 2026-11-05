# Decisiones tomadas

Registro de decisiones y su motivo. Agregar al final, con fecha.

## 05/11/2026

- **Flujo de ramas.** Se trabaja en local; push solo al cerrar un feature importante, siempre a `develop`. `master` es producción y no se toca sin instrucción explícita.
- **IDs y códigos automáticos.** Variables (`V##`), reglas (`R##`), acciones (`A##`) y condiciones (entero) los asigna el backend. El código de la regla es igual al ID y no se edita. Motivo: evitar IDs arbitrarios o duplicados.
- **Baja lógica.** Nada se borra; se desactiva y se puede reactivar. Motivo: trazabilidad y reversibilidad.
- **Al reactivar una regla vuelve a BORRADOR**, no a ACTIVA. Pendiente de confirmación del equipo.
- **Regla ACTIVA bloquea condiciones y acciones.** Hay que desactivarla antes de modificarlas. Hoy los datos propios de la regla sí se pueden editar; falta decidir si debe permitirse.
- **Una condición inactiva libera su orden** y no cuenta para validaciones.
- **No se da de baja una variable usada por una regla activa.**
- **`id_version_regla` no se calcula desde el ABM.** Se desconoce la fórmula del proceso original y recalcularla distinto dejaría hashes inconsistentes. Ver `docs/Pendiente_id_version_regla.md`.
- **Tests contra la base de desarrollo con rollback**, en lugar de una base aparte. Motivo: las consultas usan sintaxis de SQL Server (`UPDLOCK`, `TOP`), que no corre en SQLite.
- **Configuración por ambiente** por variables (`CORS_ORIGINS`, `VITE_API_URL`, `backend/.env`); el `.env` real no se versiona.
- **Los catálogos globales de condiciones y acciones no existen:** cada condición y acción pertenece a una regla, y se administran desde el detalle de la regla.
- **Auditoría en tabla `dbo.auditoria`** (script `docs/sql/001_auditoria.sql`): un registro por alta, edición, baja, activación y reactivación, con usuario, fecha y JSON antes/después, en la misma transacción del cambio. Hasta que haya login el usuario sale del header `X-Usuario` (`anonimo` si falta); es provisorio y falsificable.
