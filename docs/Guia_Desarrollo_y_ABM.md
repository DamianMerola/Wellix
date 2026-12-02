# Guía de desarrollo y ABM de Wellix

Este documento explica cómo está armado Wellix, dónde está cada parte y qué
hay que modificar cuando se necesita cambiar el comportamiento del ABM.

La aplicación actual administra la configuración del motor de reglas. No
ejecuta todavía las reglas sobre datos de telemetría.

## 1. Arquitectura general

```text
Navegador
   |
   v
React + Vite (frontend, puerto 5173)
   |
   v
FastAPI (backend, puerto 8000)
   |
   v
SQL Server: base configurada en backend/.env
```

### Carpetas principales

| Carpeta | Contenido |
|---|---|
| `backend/app/` | API FastAPI y acceso a SQL Server |
| `backend/app/routers/` | Endpoints y reglas de negocio del ABM |
| `backend/app/schemas/` | Validaciones de entrada y salida |
| `backend/tests/` | Pruebas automáticas del backend |
| `frontend/src/` | Pantallas React y llamadas a la API |
| `docs/` | Documentación funcional, despliegue y SQL |
| `docs/contexto/` | Decisiones, glosario, modelo y pendientes |
| `frontend/dist/` | Build generado; no se versiona |

## 2. Cómo iniciar el sistema

Desde `C:\Dev\Wellix`:

```powershell
# Backend
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

En otra terminal:

```powershell
cd frontend
npm run dev
```

URLs útiles:

- Aplicación: `http://localhost:5173`
- Documentación interactiva de la API: `http://localhost:8000/docs`
- Estado del backend: `http://localhost:8000/health`

### Configuración

El backend lee `backend/.env`. Ese archivo no se versiona.
`backend/.env.example` muestra las variables esperadas:

- `DB_SERVER`
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`
- `DB_DRIVER`
- `CORS_ORIGINS`

El frontend puede usar `frontend/.env.production` con `VITE_API_URL`.
Si no se define, `frontend/src/api.js` usa automáticamente el mismo host del
navegador y el puerto `8000`.

## 3. Entrada de la API

El archivo `backend/app/main.py`:

1. Crea la aplicación FastAPI.
2. Configura CORS para permitir que el frontend llame al backend.
3. Registra los routers de Variables, Reglas, Condiciones y Acciones.
4. Expone `/health`.

Los routers se importan así:

```python
app.include_router(variables_router)
app.include_router(reglas_router)
app.include_router(condiciones_router)
app.include_router(acciones_router)
```

Cuando se agrega una nueva entidad, normalmente hay que:

1. Crear su schema en `backend/app/schemas/`.
2. Crear su router en `backend/app/routers/`.
3. Importarlo y registrarlo en `main.py`.
4. Agregar pruebas.
5. Crear o actualizar la pantalla React.

## 4. Acceso a SQL Server

`backend/app/database.py` crea el `engine` de SQLAlchemy usando la
configuración de `backend/.env`.

Las consultas se escriben con SQL parametrizado:

```python
connection.execute(
    text("SELECT ... WHERE id_variable = :id"),
    {"id": id_variable},
)
```

No se deben concatenar valores recibidos del usuario en SQL.

### Transacciones

- Lecturas: `with engine.connect() as connection`
- Altas, modificaciones y bajas: `with engine.begin() as connection`

`engine.begin()` confirma la transacción si todo termina bien y revierte si
se produce una excepción.

En altas de IDs se usan `UPDLOCK, HOLDLOCK`. Esto evita que dos usuarios
obtengan el mismo próximo ID al mismo tiempo.

## 5. ABM de Variables

### Archivos

- Backend: `backend/app/routers/variables.py`
- Validaciones: `backend/app/schemas/variables.py`
- Pantalla: `frontend/src/pages/Variables.jsx`

### Datos administrados

Una Variable tiene, entre otros:

- `id_variable`: código automático `V##`.
- `sistema`
- `prioridad`
- `nombre_variable`
- `unidad`
- `tipo_dato`
- `fuente`
- `valor_maximo`
- `valor_minimo`
- `frecuencia`
- `agrupacion`
- `detalle`
- `disponible`
- `disponibilidad`
- `activo`

### Alta

El backend calcula el siguiente ID consultando el número mayor existente:

```text
V01, V02, V03 ... V45
```

El usuario no elige el ID. Antes de insertar se valida que no exista otra
variable con el mismo nombre dentro del mismo sistema.

### Edición

La edición modifica los datos descriptivos y los límites, pero conserva el
`id_variable`.

Los campos se validan en `schemas/variables.py`. Si una variable histórica
tiene campos nulos, se puede consultar, pero al editar debe completarse la
información obligatoria.

### Baja y reactivación

No se elimina físicamente una variable:

- Desactivar: `activo = 0`
- Reactivar: `activo = 1`

Antes de desactivar, `_reglas_activas_que_usan()` revisa si la variable está
usada por una regla ACTIVA. Si es así, devuelve HTTP 409.

## 6. ABM de Reglas

### Archivos

- Backend: `backend/app/routers/reglas.py`
- Validaciones: `backend/app/schemas/reglas.py`
- Pantalla: `frontend/src/pages/Reglas.jsx`
- Detalle: `frontend/src/pages/DetalleRegla.jsx`

### Datos principales

Una Regla tiene:

- `id_regla`: código automático `R##`.
- `codigo_regla`: se fuerza al mismo valor que `id_regla`.
- `nombre`
- `descripcion`
- `sistema`
- `categoria`
- `tipo_regla`
- `condicion_texto`
- `ventana_texto`
- `accion_recomendada`
- `estado`

### Estados

```text
BORRADOR -> ACTIVA -> INACTIVA
INACTIVA -> BORRADOR
```

Una regla nueva comienza en `BORRADOR`.

Para pasar a `ACTIVA` debe tener:

- Al menos una condición activa.
- Al menos una acción activa.

Una regla ACTIVA no permite modificar, desactivar ni agregar condiciones o
acciones. Primero hay que desactivarla.

Los datos propios de la regla sí se pueden editar actualmente, incluso si
está ACTIVA.

### ID automático

El backend busca el número mayor de los IDs `R##`, bloquea la lectura y suma
uno. No se debe elegir manualmente un ID desde el frontend.

## 7. ABM de Condiciones

### Archivos

- Backend: `backend/app/routers/reglas_condiciones.py`
- Validaciones: `backend/app/schemas/condiciones_acciones.py`
- Pantalla: `frontend/src/pages/DetalleRegla.jsx`

Las condiciones siempre pertenecen a una regla. Por eso sus rutas son
anidadas:

```text
/reglas/{id_regla}/condiciones
```

### Campos

- `id_variable`
- `tipo_condicion`
- `direccion`
- `operador`
- `ventana_min`
- `tipo_ventana`
- `operador_logico`
- `valor_umbral`
- `pct_cambio`
- `pct_setpoint`
- `pct_tolerancia`
- `id_variable_setpoint`
- `ventana_referencia_min`
- `ventana_texto`

### Comodín `TODAS`

`TODAS` representa un alcance general, no una variable física concreta.

Decisión funcional actual para R02:

- R02 debe aplicarse solamente a variables con `valor_maximo` y
  `valor_minimo` definidos.
- `V36 - Carta` no aplica porque no tiene límites físicos.

El ABM administra esta configuración, pero todavía no existe un evaluador que
ejecute R02 sobre datos de telemetría. La decisión está documentada en:

- `docs/contexto/decisiones.md`
- `docs/contexto/glosario.md`
- `docs/contexto/pendientes.md`

### Orden automático

El campo `orden` se muestra en la respuesta, pero no se acepta como decisión
del usuario. Al crear, `_siguiente_orden()` asigna:

```text
MAX(orden de condiciones activas) + 1
```

Al editar una condición se conserva su orden.

Al desactivar una condición, su orden queda libre. Una condición desactivada
no aparece normalmente y puede verse activando "Incluir inactivas".

### Validación de variables

`_validar_variable()` comprueba que:

- La variable exista.
- Esté activa.
- O sea el comodín `TODAS`.

También se valida la variable de setpoint cuando corresponde.

## 8. ABM de Acciones

### Archivos

- Backend: `backend/app/routers/reglas_acciones.py`
- Validaciones: `backend/app/schemas/condiciones_acciones.py`
- Pantalla: `frontend/src/pages/DetalleRegla.jsx`

Una Acción pertenece a una regla y tiene:

- `id_accion`: código automático `A##`.
- `tipo_accion`
- `severidad`
- `canal_notificacion`
- `destinatario`
- `activo`

Actualmente el único tipo permitido es `ALERTA`.

La baja es lógica, igual que en Variables y Condiciones.

## 9. Cómo funcionan las validaciones

Los schemas Pydantic validan el formato antes de llegar al SQL:

- Campos obligatorios.
- Valores permitidos mediante `Literal`.
- Números y rangos.
- Longitudes máximas.
- Conversión de vacíos a `None`.

Ejemplo:

```python
TipoVentana = Literal["DENTRO_DE", "INSTANTANEA", "SOSTENIDA"]
```

Si el valor no está permitido, FastAPI devuelve HTTP 422.

Errores de negocio devuelven:

- HTTP 404: registro inexistente.
- HTTP 409: conflicto o estado no permitido.
- HTTP 422: dato inválido.

El frontend muestra `body.detail` mediante `frontend/src/api.js`.

## 10. Cómo funciona el frontend

### Navegación

`frontend/src/App.jsx` define las pantallas:

- `/`: Inicio.
- `/variables`: ABM de Variables.
- `/reglas`: ABM de Reglas.

El detalle de una regla se muestra desde `Reglas.jsx` y usa
`DetalleRegla.jsx` para administrar sus condiciones y acciones.

### Llamadas HTTP

Todas las llamadas pasan por `frontend/src/api.js`:

```javascript
api("/variables")
api("/reglas", { method: "POST", body: JSON.stringify(datos) })
```

La función:

1. Agrega la URL base.
2. Envía JSON.
3. Revisa `res.ok`.
4. Convierte los errores de FastAPI en un mensaje visible.

### Popups

Las altas y ediciones se realizan en formularios modales dentro de:

- `Variables.jsx`
- `Reglas.jsx`
- `DetalleRegla.jsx`

Para agregar un campo nuevo hay que modificar, como mínimo:

1. El schema del backend.
2. La consulta SQL del router.
3. El `INSERT` o `UPDATE`.
4. La respuesta `Out`.
5. El estado inicial del formulario React.
6. La tabla o popup donde se muestra.
7. Las pruebas.

## 11. Auditoría

### Archivos

- Código: `backend/app/auditoria.py`
- SQL inicial: `docs/sql/001_auditoria.sql`

Cada alta, modificación, activación, desactivación y reactivación registra:

- Usuario.
- Entidad.
- ID de entidad.
- Acción.
- Estado anterior.
- Estado posterior.
- Regla asociada cuando corresponde.

El usuario se obtiene del header `X-Usuario`. Si no se envía, se registra
`anonimo`. Esto es provisorio hasta implementar autenticación.

La auditoría se registra dentro de la misma transacción del cambio. Si el
cambio falla, no debe quedar una auditoría de éxito.

## 12. Pruebas

Archivo principal:

```text
backend/tests/test_abm.py
```

Configuración:

```text
backend/tests/conftest.py
```

Ejecutar:

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests
```

Las pruebas usan la base configurada, pero trabajan dentro de una transacción
que se revierte. No deben usarse para probar contra producción.

Las pruebas cubren:

- Alta, edición y baja de Variables.
- IDs automáticos.
- Validaciones.
- Estados de Reglas.
- Requisitos para activar.
- Alta, edición y baja de Condiciones.
- Orden automático.
- Alta, edición y baja de Acciones.
- Bloqueo de condiciones y acciones en reglas ACTIVA.
- Auditoría.

Si se modifica una regla de negocio, primero hay que agregar o actualizar una
prueba que falle antes del cambio.

## 13. Cambiar una regla de negocio: procedimiento recomendado

1. Identificar dónde se aplica:
   - Schema: formato y tipos.
   - Router: validación y SQL.
   - Frontend: formulario y presentación.
   - Tests: comportamiento esperado.
2. Buscar código existente antes de duplicar lógica.
3. Cambiar backend y frontend de forma consistente.
4. Agregar una prueba enfocada en el caso nuevo.
5. Ejecutar:

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests
```

6. Si se tocó el frontend:

```powershell
cd frontend
npm run build
```

7. Revisar `git diff` y `git status`.
8. No incluir `.env`, contraseñas, archivos de base ni datos sensibles.

## 14. Cambiar la estructura de la base

Los scripts SQL versionados están en `docs/sql/`.

Al agregar una columna o tabla:

1. Crear un script SQL numerado.
2. Documentar para qué sirve.
3. Actualizar el router y los schemas.
4. Actualizar el frontend.
5. Actualizar pruebas y documentación de despliegue.
6. Ejecutar el script manualmente en cada ambiente autorizado.

El ABM no crea automáticamente las tablas principales de Wellix. La base
debe existir y la conexión debe apuntar al ambiente correcto.

## 15. Versionado y ramas

Ramas actuales:

- `develop`: desarrollo.
- `master`: versión productiva.

La versión interna publicada es `v1.0.0-interna`.

Reglas de trabajo:

- Trabajar normalmente en `develop`.
- No cambiar la versión por cada modificación documental.
- No tocar `master` sin autorización explícita.
- No hacer commit de `.env`.
- Los commits deben describir el cambio en español.

## 16. Documentación relacionada

- `README.md`: instalación y ejecución rápida.
- `docs/Version_1.0_interna.md`: alcance de la versión interna.
- `docs/Despliegue_Damian.md`: instalación en Windows Server.
- `docs/Despliegue.md`: checklist de despliegue.
- `docs/contexto/modelo_datos.md`: tablas y campos.
- `docs/contexto/glosario.md`: términos funcionales.
- `docs/contexto/decisiones.md`: decisiones confirmadas.
- `docs/contexto/pendientes.md`: temas aún abiertos.
- `docs/sql/001_auditoria.sql`: tabla de auditoría.

## 17. Qué todavía no hace Wellix

La versión actual es un ABM, no el motor completo. Todavía falta, según el
alcance definido:

- Login y roles.
- Usuario real para auditoría.
- Ejecución de reglas contra datos de telemetría.
- Definición completa del comportamiento de cada tipo de condición.
- Cálculo de `id_version_regla` y generación de snapshots.
- HTTPS definitivo, servicio de FastAPI, backups y monitoreo.
- Tabla y proceso para KPI.

