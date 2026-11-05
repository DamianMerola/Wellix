# Wellix – Resumen ejecutivo de avance

Fecha: 05/11/2026 (actualizado; versión anterior 04/11/2026)

> **Actualización 05/11 (tarde):** Node.js quedó instalado; el frontend compila y se probó en el navegador contra la BD de desarrollo (Variables, Reglas y, dentro del detalle de cada regla, alta/edición/baja de Condiciones y Acciones). Las secciones de abajo que dicen que el frontend no pudo ejecutarse o que falta Node quedaron desactualizadas.

> **Actualización 05/11:** la baja individual de condiciones y acciones quedó incorporada al código (`desactivar`/`reactivar` por ítem, filtro `incluir_inactivas`) y la migración 002 está aplicada en Wellix_dv (verificado). Los endpoints no se ejercitaron aún contra un servidor en vivo: solo se verificó que cargan y que los listados funcionan; la prueba de escritura fue manual en SQL Server Management Studio.

## Qué es
Aplicación para administrar el motor de reglas de Wellix: Variables, Reglas, Condiciones y Acciones. Backend FastAPI + SQL Server; frontend React.

## Alcance y honestidad del avance
El alcance pedido era **hasta Reglas** (Variables y Reglas). Se avanzó además con **Condiciones y Acciones, solo backend**, y con un **esqueleto de frontend** que **nunca pudo ejecutarse ni compilarse** porque este equipo no tiene Node.js. Lo del frontend es código escrito, no verificado.

## Dónde estamos

| Componente | Backend | Frontend | Estado |
|---|---|---|---|
| Variables | Completo y probado contra la BD | Escrito, sin compilar ni probar | ✅ Backend listo |
| Reglas | Completo y probado contra la BD | Escrito, sin compilar ni probar | ✅ Backend listo |
| Condiciones | Alta, edición y baja individual hechas; escrituras probadas con transacción revertida (la baja individual solo en lectura) | No iniciado | 🟡 Extra |
| Acciones | Alta, edición y baja individual hechas; ídem | No iniciado | 🟡 Extra |

**Variables** (44 en la BD): alta con ID automático (V##), modificación, baja lógica con reactivación y listado con filtro de inactivas. Validaciones de campos, prioridad 1-3 y nombre único por sistema. La baja se bloquea (409) si la variable la usa una regla activa.

**Reglas** (19 en la BD, todas en BORRADOR): alta con ID automático (R##), modificación y ciclo de vida BORRADOR → ACTIVA → INACTIVA (baja lógica, sin borrado físico). Validaciones y unicidad de código y de nombre por sistema.

Ambos ABM usan consultas parametrizadas, son seguros ante altas concurrentes, y CORS está configurado para el frontend. Documentación detallada en `docs/ABM_Variables.md` y `docs/ABM_Reglas.md`.

**Condiciones** (50 en la BD) y **Acciones** (19 en la BD): se gestionan dentro de cada regla. No se pueden crear ni modificar si la regla está ACTIVA. Las variables que usan deben existir y estar activas. Como la baja lógica por ítem requiere un cambio en la BD (script 002, no aplicado), por ahora la baja se hace sobre la regla completa. Detalle en `docs/ABM_Condiciones_Acciones.md`.

## Cambios en la base de datos

| Script | Qué hace | Estado |
|---|---|---|
| `backend/sql/001_variable_activo.sql` | Agrega la columna `activo` a variables | **Aplicado** en Wellix_dv. Ejecutar en otros ambientes |
| `backend/sql/002_condicion_accion_activo.sql` | Agrega `activo` a condiciones y acciones (baja lógica por ítem) | **Aplicado** en Wellix_dv (verificado 05/11). Ejecutar en otros ambientes |

## Bloqueo actual: Node.js
Node.js no está instalado en este equipo y no se pudo instalar: el sistema de permisos bloqueó la instalación y la descarga de una versión portable. Sin Node no se puede compilar ni probar el frontend. Se solicita la instalación a Sistemas (ver Anexo).

## Qué falta
1. Instalar Node.js, compilar y probar el frontend (Variables y Reglas).
2. Pantallas de Condiciones y Acciones.
3. Probar contra un servidor en vivo la baja individual de condiciones y acciones.
4. Pruebas automáticas: hoy todo se probó a mano contra la BD.

## Decisiones pendientes del equipo
- Confirmar **AIB** como sistema válido (la BD ya tiene 12 variables AIB; la especificación original solo mencionaba PCP y BES).
- Definir si se puede **editar una regla ACTIVA**.
- Definir el cálculo de `id_version_regla` y su relación con `regla_snapshot`.
- Definir si activar una regla debe exigir al menos una condición y una acción (recomendado).
- Al reactivar una regla vuelve a BORRADOR (no a ACTIVA); confirmar.
- Migración 002: ya aplicada en Wellix_dv; confirmar que el equipo la acepta para otros ambientes.
- Confirmar los operadores `<=` y `O` (lógico), agregados por criterio propio y no presentes en los datos actuales.

## Riesgos
- Sin Node no se valida la experiencia de usuario; el frontend puede tener errores sin detectar.
- Las 19 reglas están en BORRADOR, por lo que la protección de baja de variables todavía no se ejercitó con datos reales.
- Condiciones y Acciones se probaron con transacciones revertidas, no con un servidor en vivo.
- Si hay otros ambientes, el script 001 debe correrse antes de desplegar el backend.

## Próximos pasos
1. Sistemas instala Node.js.
2. Compilar y probar el frontend, y documentarlo.
3. El equipo resuelve las decisiones pendientes.
4. Completar las pantallas de Condiciones y Acciones.

## Anexo: ticket a Sistemas
**Asunto:** Instalación de Node.js LTS en equipo de desarrollo (Proyecto Wellix)

**Pedido:** instalar Node.js 20 LTS o superior (incluye `npm`) en el equipo de desarrollo, agregado al `PATH`. Instalador en https://nodejs.org, o por consola `winget install OpenJS.NodeJS.LTS`.

**Motivo:** el frontend de Wellix usa React con Vite. Sin Node.js no se puede instalar dependencias, compilar ni levantar el servidor de desarrollo. El backend ya está listo y probado.

**Red:** acceso a `https://registry.npmjs.org`. Si hay proxy, indicar su configuración para `npm`.

**Criterio de aceptación:** en una terminal nueva funcionan `node --version` y `npm --version`.
