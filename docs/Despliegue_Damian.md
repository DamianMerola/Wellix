# Despliegue de Wellix en servidor Windows

Este documento es para Damian. El repositorio contiene el código y las plantillas
de configuración, pero **no contiene contraseñas ni archivos `.env` reales**.

## 1. Requisitos del servidor

- Windows Server o Windows con acceso permanente.
- Python 3.11 o compatible.
- Node.js LTS, solo para compilar el frontend.
- Microsoft ODBC Driver 18 for SQL Server.
- Acceso de red desde el servidor hacia SQL Server.
- Puertos definidos por Sistemas (por ejemplo, 80/443).
- Permiso para instalar servicios o usar IIS.

## 2. Obtener el código

Clonar el repositorio y usar la rama `develop`:

```powershell
git clone <URL_DEL_REPOSITORIO> C:\Wellix
Set-Location C:\Wellix
git checkout develop
```

No usar `master`: es el ambiente productivo y no se modifica sin autorización.

## 3. Configurar el backend

Crear el entorno virtual e instalar dependencias:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Copiar `backend\.env.example` como `backend\.env` y completar:

```env
DB_SERVER=servidor_sql
DB_NAME=Wellix_dv
DB_USER=usuario_con_permisos_minimos
DB_PASSWORD=contraseña_fuera_del_repositorio
DB_DRIVER=ODBC Driver 18 for SQL Server
CORS_ORIGINS=https://URL_DE_WELLIX
```

La tabla de auditoría debe existir en la base. Ejecutar una vez:

```text
docs\sql\001_auditoria.sql
```

El script debe ejecutarse en cada base donde se instale Wellix. No ejecutar los
tests contra producción.

## 4. Compilar el frontend

```powershell
Set-Location C:\Wellix\frontend
npm install
Copy-Item .env.example .env.production
```

Editar `frontend\.env.production`:

```env
VITE_API_URL=https://URL_DE_LA_API
```

Compilar:

```powershell
npm run build
```

El resultado queda en `frontend\dist`. No se debe ejecutar `npm run dev` en el
servidor compartido.

## 5. Ejecutar el backend

Para una prueba técnica:

```powershell
Set-Location C:\Wellix
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Para usuarios reales, FastAPI debe ejecutarse como servicio y quedar detrás de
IIS o un reverse proxy con HTTPS. No usar `--reload`.

## 6. Publicar el frontend

Servir `frontend\dist` con IIS o el servidor web definido por Sistemas.
Configurar el reverse proxy para enviar `/api` o la ruta acordada hacia
FastAPI. La configuración final de rutas debe coincidir con `VITE_API_URL`.

## 7. Validación antes de entregar

- Abrir la URL desde otra PC.
- Verificar `GET /health`.
- Crear y editar una variable.
- Crear una regla, una condición y una acción.
- Confirmar que no se activa una regla sin condición y acción activas.
- Activar, desactivar y reactivar una regla.
- Consultar que los cambios se registren en `dbo.auditoria`.
- Confirmar que la base y las credenciales sean las correctas.
- Probar permisos de los usuarios piloto.

## Pendientes que no resuelve este MVP

- Login y roles dentro de Wellix.
- Usuario autenticado real en la auditoría; hoy el backend acepta `X-Usuario`
  y usa `anonimo` si no llega.
- URL, certificado HTTPS y reverse proxy.
- Servicio permanente y monitoreo.
- Separación formal entre base de desarrollo, testing y producción.
