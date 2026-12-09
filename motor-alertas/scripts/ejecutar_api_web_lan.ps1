param(
    [Parameter(Mandatory = $true)]
    [string]$PythonExe,
    [Parameter(Mandatory = $true)]
    [string]$HostAddress,
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$logDir = Join-Path $root "informes\logs"
$logFile = Join-Path $logDir "api_web.log"
$stdoutFile = Join-Path $logDir "api_web.stdout.tmp"
$stderrFile = Join-Path $logDir "api_web.stderr.tmp"
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
Set-Location $root

"[$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))] Iniciando API web en ${HostAddress}:$Port." |
    Add-Content -Path $logFile -Encoding UTF8

try {
    $proceso = Start-Process -FilePath $PythonExe `
        -ArgumentList @("-u", "-m", "wellix", "servir", "--host", $HostAddress, "--puerto", "$Port") `
        -WorkingDirectory $root -Wait -PassThru `
        -RedirectStandardOutput $stdoutFile -RedirectStandardError $stderrFile
    foreach ($archivo in @($stdoutFile, $stderrFile)) {
        if (Test-Path $archivo) {
            Get-Content -LiteralPath $archivo | Add-Content -Path $logFile -Encoding UTF8
            Remove-Item -LiteralPath $archivo -Force
        }
    }
    "[$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))] API web finalizada (código $($proceso.ExitCode))." |
        Add-Content -Path $logFile -Encoding UTF8
    exit $proceso.ExitCode
}
catch {
    "[$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))] Error al iniciar API web: $_" |
        Add-Content -Path $logFile -Encoding UTF8
    foreach ($archivo in @($stdoutFile, $stderrFile)) {
        if (Test-Path $archivo) {
            Remove-Item -LiteralPath $archivo -Force
        }
    }
    exit 1
}
