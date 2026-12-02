# Wellix 1.0 interna

## Estado

Versión interna para despliegue y prueba con usuarios piloto. No es todavía una
versión productiva definitiva.

## Incluye

- ABM de Variables.
- ABM de Reglas.
- ABM de Condiciones y Acciones dentro del detalle de cada regla.
- IDs automáticos para variables, reglas, condiciones y acciones.
- Baja lógica y reactivación.
- Estados de reglas: BORRADOR, ACTIVA e INACTIVA.
- Bloqueo de condiciones y acciones cuando la regla está ACTIVA.
- Activación solo con al menos una condición activa y una acción activa.
- Orden automático de condiciones.
- Operadores lógicos `Y` y `O` combinables.
- Formularios de alta y edición en popup.
- Campos completos de Variables.
- Auditoría de cambios en `dbo.auditoria`.
- Configuración por ambiente.
- Tests automáticos del backend.
- Documentación para despliegue en servidor Windows.

## Falta para producción

- Login real e integración con usuarios corporativos.
- Roles y permisos.
- Reemplazar `X-Usuario`/`anonimo` por el usuario autenticado en la auditoría.
- URL estable y certificado HTTPS.
- Ejecutar FastAPI como servicio permanente.
- Definir usuario SQL con permisos mínimos.
- Separar formalmente desarrollo, pruebas y producción.
- Backups, logs y monitoreo.
- Pruebas de errores operativos y concurrencia.
- Definir el cálculo de `id_version_regla` con el autor del proceso original.
- Definir el proceso de actualización y aprobación de versiones.

## Requisitos para usar esta versión

- Ejecutar `docs/sql/001_auditoria.sql` en la base del ambiente.
- Configurar `backend/.env` sin subirlo al repositorio.
- Configurar `frontend/.env.production` antes de compilar.
- Seguir `docs/Despliegue_Damian.md`.
- Usar únicamente datos y credenciales del ambiente interno.

