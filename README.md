# Wellix

Administración de Reglas Wellix

## Objetivo

Permitir la administración de:

- Variables
- Reglas
- Condiciones
- Acciones

## Arquitectura

### Backend

- Python
- FastAPI

### Frontend

- React

## Estructura

backend/
frontend/

## Estado

**Versión 1.0 interna.** Lista para despliegue controlado y prueba piloto. Ver
`docs/Version_1.0_interna.md` para lo incluido y lo pendiente antes de
producción.

ABM de Variables, Reglas, Condiciones y Acciones funcionando (ver `docs/`).

## Cómo ejecutarlo

Requisitos: Python con el entorno `.venv`, Node.js, y `backend/.env` con la conexión a SQL Server (no se versiona; usar `backend/.env.example` como plantilla).

Configuración por ambiente:
- Backend: `CORS_ORIGINS` en `backend/.env` (orígenes del frontend permitidos, separados por coma). Por defecto solo `localhost`.
- Frontend: `VITE_API_URL` al compilar (`frontend/.env.example`). Por defecto `http://localhost:8000`.

Backend (desde la raíz del repo):

```
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

Frontend (desde `frontend/`; la primera vez correr `npm install`):

```
npm run dev
```

- ABM: http://localhost:5173
- Documentación de la API: http://localhost:8000/docs

## Integración en Wellix

En producción, la ruta raíz `/` abre el dashboard de Wellix en `/Wellix/`.
La opción **Configuración**, debajo de **Reglas** en el menú del dashboard,
abre el ABM de Variables y Reglas dentro de Wellix. La aplicación React sigue
publicada en la raíz del sitio; su pantalla de configuración está en
`/configuracion/`.

## Prueba MVP desde otra PC

Para que otro usuario pruebe Wellix desde la misma red local:

1. En la PC donde está el proyecto, obtener la IPv4 con `ipconfig`.
2. En `backend/.env`, agregar esa IP al origen permitido:

   ```
   CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://IP_DE_TU_PC:5173
   ```

3. Iniciar el backend con `--host 0.0.0.0` y el frontend con `npm run dev`.
4. Desde la PC de Damian abrir `http://IP_DE_TU_PC:5173`.

El frontend detecta automáticamente el mismo host para llamar al backend en el puerto `8000`. Si Windows Firewall pregunta, permitir Python y Node.js solamente en la red privada. Esta modalidad es para prueba interna: todavía no tiene autenticación ni HTTPS.

## Tests

Desde la raíz del repo (requiere `pytest` y `httpx2`). Escriben en la BD configurada pero revierten todo al final:

```
.\.venv\Scripts\python.exe -m pytest backend/tests
```
