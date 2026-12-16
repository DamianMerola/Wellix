$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$envFile = Join-Path $root ".env"
if (-not (Test-Path $envFile)) {
    throw "No existe .env en $root."
}

$secureToken = Read-Host "Token del service principal de Databricks" -AsSecureString
if ($secureToken.Length -eq 0) {
    throw "El token no puede estar vacío."
}

$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureToken)
try {
    $token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    if ($token -match "[`r`n]") {
        throw "El token contiene caracteres de nueva línea."
    }

    $lines = [System.Collections.Generic.List[string]]::new()
    $lines.AddRange([System.IO.File]::ReadAllLines($envFile))
    $authFound = $false
    $tokenFound = $false
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match '^\s*DATABRICKS_AUTH\s*=') {
            $lines[$i] = "DATABRICKS_AUTH=token"
            $authFound = $true
        }
        elseif ($lines[$i] -match '^\s*DATABRICKS_TOKEN\s*=') {
            $lines[$i] = "DATABRICKS_TOKEN=$token"
            $tokenFound = $true
        }
    }
    if (-not $authFound) {
        $lines.Add("DATABRICKS_AUTH=token")
    }
    if (-not $tokenFound) {
        $lines.Add("DATABRICKS_TOKEN=$token")
    }

    [System.IO.File]::WriteAllLines($envFile, $lines.ToArray(), [System.Text.Encoding]::UTF8)
}
finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    $token = $null
}

Write-Output "Credencial guardada en .env; el token no se mostró en pantalla."
Write-Output "El archivo .env contiene secretos: mantenerlo fuera de repositorios compartidos."
