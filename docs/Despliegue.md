# Despliegue de Wellix: de `localhost` a usuarios reales

## Pipeline de producción

El pipeline vigente es `azure-pipelines.yml` y despliega desde `master` en el
servidor IIS de producción. Cada release se publica bajo
`C:\inetpub\wellix\releases\<BuildId>` y `current` apunta al release activo.
El paso de despliegue asocia la aplicación IIS `/Wellix` con
`C:\inetpub\wellix\current\frontend` en el sitio que tiene el binding del host
`wellix.grupocapsa.net`; no debe usarse la ruta del servidor de desarrollo.

La validación de producción debe comprobar las mismas rutas que usan los
usuarios: `/Wellix/`, `/Wellix/configuracion/` y
`/Wellix/api-config/health`. El pipeline debe hacer rollback si alguna falla.

El ABM (Variables, Reglas, Condiciones y Acciones) está publicado en `develop`.
La publicación de producción se ejecuta desde `master` con el pipeline indicado
arriba; `docs/Despliegue_Damian.md` contiene instrucciones manuales históricas y
no sustituye ese flujo.

## Criterio de salida

| Estado | Ítem |
|---|---|
| ✅ | ABM Variables probado |
| ✅ | ABM Reglas probado |
| ✅ | Baja y reactivación probadas |
| ✅ | Condiciones y Acciones probadas |
| ✅ | Tests automáticos del backend (`backend/tests`) |
| ✅ | Flujo React → API → SQL Server probado por otro usuario, desde otra PC |
| ⬜ | Manejo de errores probado (caída de la base o de la red, no solo 409/422) |
| ⬜ | Autenticación y roles |
| ✅ | Auditoría implementada; falta reemplazar el usuario provisorio cuando haya login |
| ✅ | Configuración por ambiente (sin `localhost` fijo) |
| ⬜ | Despliegue en ambiente compartido con URL estable y HTTPS |
| ⬜ | Base y credenciales definitivas (permisos mínimos) |
| ⬜ | Respaldo, logs y monitoreo |
| ⬜ | Piloto formal con 1 o 2 usuarios en el servidor de Damian |

## Brechas detectadas en el código

1. **Sin autenticación.** La API no pide login: quien llegue a la URL puede crear, editar o dar de baja reglas. Es el bloqueante principal.
2. **Sin auditoría.** Las tablas no guardan usuario ni fecha de cambio.
3. **`localhost` fijo.** CORS en `backend/app/main.py` y `API_URL` en `frontend/src/api.js` (o `VITE_API_URL` al compilar).
4. **Servidores de desarrollo.** Hoy corre `uvicorn --reload` y `vite dev`. Para compartir: `npm run build` y servir `frontend/dist` como estático (junto a la API o detrás de un proxy), con la API como servicio.
5. **Base y credenciales.** Usa `Wellix_dv` con un usuario SQL (la contraseña está pendiente de rotar). Falta definir usuario con permisos mínimos y separación desarrollo/producción.
6. **Concurrencia.** Si dos personas editan la misma regla, gana el último en guardar sin aviso.
7. **Los tests escriben en la base configurada** (con rollback). No deben apuntar a producción.
8. **`id_version_regla`.** Ver `docs/Pendiente_id_version_regla.md`: definirlo antes de que otros usuarios modifiquen reglas que consume el motor.
9. **Reglas ACTIVA.** Hoy se pueden editar los datos de la regla (no sus condiciones ni acciones). Definir si debe permitirse en producción.

## Preguntas para Sistemas / infraestructura

**Dónde corre**
- ¿Hay un servidor (Windows Server, IIS, VM, Azure App Service) para alojarlo? ¿Quién lo administra?
- ¿Qué URL tendrá (por ejemplo `wellix.<dominio>`) y quién emite el certificado HTTPS?
- ¿Se puede instalar Python y Node.js en ese servidor, o hay que empaquetarlo (contenedor, ejecutable)?
- ¿Desde qué redes se accede: solo red interna, VPN o internet?

**Quién entra**
- ¿Hay un proveedor de identidad (Entra ID / Active Directory) para inicio de sesión con el usuario corporativo?
- ¿Qué roles se necesitan? Ejemplo: solo lectura, editor de reglas, administrador.
- ¿Quiénes son los usuarios piloto?

**Base de datos**
- ¿La base de producción es otra instancia o la misma `Wellix_dv`? ¿Quién la administra?
- ¿Puede crearse un usuario de base con permisos solo sobre las tablas del ABM (o autenticación integrada de Windows en lugar de usuario y contraseña)?
- ¿Cómo se gestionan respaldos y cambios de esquema (migraciones)?
- ¿Dónde se guardan las credenciales (variables de entorno del servidor, gestor de secretos)?

**Operación**
- ¿Dónde se registran logs y cómo se monitorea que el servicio esté arriba?
- ¿Qué proceso de cambios y de versionado se sigue (repositorio, pipeline, aprobaciones)?

## Orden sugerido

1. Definir con Sistemas ambiente, URL y método de autenticación (condiciona todo lo demás).
2. Configurar la base, `backend/.env` y `dbo.auditoria` en el servidor.
3. Compilar el frontend y desplegarlo con IIS o reverse proxy.
4. Ejecutar FastAPI como servicio, sin `--reload`.
5. Definir login y roles en la API y en React.
6. Probar errores (base caída, usuario sin permiso) y realizar el piloto.
