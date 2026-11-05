# Pendientes

Lista viva, en el orden sugerido. Actualizar al avanzar.

## Para pasar a usuarios (ver `docs/Despliegue.md`)

1. Enviar a Sistemas las preguntas de `docs/Despliegue.md` (ambiente, URL, autenticación, base).
2. Autenticación y roles (hoy la API no pide login).
3. Auditoría: usuario y fecha en altas, ediciones y bajas.
4. Servir el frontend compilado con HTTPS y la API como servicio.
5. Prueba desde otra PC y piloto con 1 o 2 usuarios.

## Del ABM

- Orden de condiciones automático al crear (hoy se sugiere pero se puede cambiar).
- Editar campos de variables hoy no cubiertos: `valor_maximo`, `valor_minimo`, `frecuencia`, `agrupacion`, `detalle`, `disponible`, `disponibilidad`.
- Que activar una regla exija al menos una condición y una acción activas.
- Consistencia de `operador_logico` entre condiciones de una misma regla.
- Definir si se puede editar una regla ACTIVA.
- Aviso ante edición concurrente de la misma regla.

## Con otras personas

- Cómo se calcula `id_version_regla` y quién genera `regla_snapshot` (`docs/Pendiente_id_version_regla.md`).
- Confirmar el glosario (`docs/contexto/glosario.md`, puntos **⚠ A confirmar**).
- Confirmar que al reactivar una regla debe volver a BORRADOR.

## Seguridad y operación

- Rotar la contraseña del usuario de `Wellix_dv` y actualizar el `.env`.
- Definir usuario de base con permisos mínimos y separación desarrollo / producción.
- Respaldos y logs.
