param(
    [Parameter(Mandatory = $true)]
    [string]$PythonExe
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$logDir = Join-Path $root "informes\logs"
$logFile = Join-Path $logDir "resumen_alertas_diario.log"
$stdoutFile = Join-Path $logDir "resumen_alertas_diario.stdout.tmp"
$stderrFile = Join-Path $logDir "resumen_alertas_diario.stderr.tmp"
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
Set-Location $root

"[$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))] Inicio del resumen diario." |
    Add-Content -Path $logFile -Encoding UTF8

try {
    $proceso = Start-Process -FilePath $PythonExe `
        -ArgumentList @("-m", "wellix", "enviar-resumen-alertas") `
        -WorkingDirectory $root -Wait -PassThru `
        -RedirectStandardOutput $stdoutFile -RedirectStandardError $stderrFile
    foreach ($archivo in @($stdoutFile, $stderrFile)) {
        if (Test-Path $archivo) {
            Get-Content -LiteralPath $archivo | Add-Content -Path $logFile -Encoding UTF8
            Remove-Item -LiteralPath $archivo -Force
        }
    }
    if ($proceso.ExitCode -ne 0) {
        "[$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))] Resumen finalizado con error (código $($proceso.ExitCode))." |
            Add-Content -Path $logFile -Encoding UTF8
    }
    exit $proceso.ExitCode
}
catch {
    "[$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))] Error al ejecutar el resumen: $_" |
        Add-Content -Path $logFile -Encoding UTF8
    foreach ($archivo in @($stdoutFile, $stderrFile)) {
        if (Test-Path $archivo) {
            Remove-Item -LiteralPath $archivo -Force
        }
    }
    exit 1
}
