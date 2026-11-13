# Prueba MVP para Damian

Esta modalidad permite que Damian use Wellix desde otra PC conectada a la misma red que la PC de desarrollo. La base de datos sigue siendo la configurada en `backend/.env` de la PC que ejecuta el backend.

## Preparación única

En la PC donde está `C:\Dev\Wellix`:

1. Abrir PowerShell y ejecutar:

   ```powershell
   ipconfig
   ```

2. Anotar la dirección **IPv4** de la red activa. Por ejemplo, `192.168.1.25`.
3. Editar `backend\.env` y agregar:

   ```text
   CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://192.168.1.25:5173
   ```

   Reemplazar `192.168.1.25` por la IPv4 real.

## Iniciar Wellix

Abrir una PowerShell en `C:\Dev\Wellix` y ejecutar:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

Abrir una segunda PowerShell en `C:\Dev\Wellix\frontend` y ejecutar:

```powershell
$env:Path += ";C:\Program Files\nodejs"
npm run dev
```

## Acceso de Damian

Damian debe abrir en su navegador:

```text
http://192.168.1.25:5173
```

Debe reemplazar la IP de ejemplo por la IPv4 real de la PC que ejecuta Wellix.

Para verificar la API desde su PC puede abrir:

```text
http://192.168.1.25:8000/health
```

Debe aparecer un JSON con `"status": "ok"`.

## Si no puede conectarse

- Ambas PCs deben estar en la misma red.
- La PC de desarrollo no debe estar usando una red marcada como pública.
- Aceptar en Windows Firewall el acceso de Python y Node.js en la red privada.
- Verificar que ambas consolas sigan abiertas.
- Verificar que la IP no haya cambiado.

Este MVP es solo para prueba interna. Todavía no incluye autenticación, permisos ni HTTPS. Damian accederá a la base configurada en el `.env` de la PC de desarrollo.
