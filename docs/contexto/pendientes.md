# Pendientes

Lista viva, en el orden sugerido. Actualizar al avanzar.

## Para pasar a usuarios (ver `docs/Despliegue.md`)

1. Enviar a Sistemas las preguntas de `docs/Despliegue.md` (ambiente, URL, autenticaciÃ³n, base).
2. AutenticaciÃ³n y roles (hoy la API no pide login).
3. AuditorÃ­a: usuario y fecha en altas, ediciones y bajas.
4. Servir el frontend compilado con HTTPS y la API como servicio.
5. Prueba desde otra PC y piloto con 1 o 2 usuarios.

## Del ABM

- Orden de condiciones automÃ¡tico al crear (hoy se sugiere pero se puede cambiar).
- Editar campos de variables hoy no cubiertos: `valor_maximo`, `valor_minimo`, `frecuencia`, `agrupacion`, `detalle`, `disponible`, `disponibilidad`.
- Validar con Damian si los campos de Variables deben ser obligatorios también en la base existente y en todos los ambientes.
- Que activar una regla exija al menos una condiciÃ³n y una acciÃ³n activas.
- Consistencia de `operador_logico` entre condiciones de una misma regla.
- Definir si se puede editar una regla ACTIVA.
- Aviso ante ediciÃ³n concurrente de la misma regla.

## Con otras personas

- CÃ³mo se calcula `id_version_regla` y quiÃ©n genera `regla_snapshot` (`docs/Pendiente_id_version_regla.md`).
- Confirmar el glosario (`docs/contexto/glosario.md`, puntos **âš  A confirmar**).
- Confirmar que al reactivar una regla debe volver a BORRADOR.

## Seguridad y operaciÃ³n

- Rotar la contraseÃ±a del usuario de `Wellix_dv` y actualizar el `.env`.
- Definir usuario de base con permisos mÃ­nimos y separaciÃ³n desarrollo / producciÃ³n.
- Respaldos y logs.
