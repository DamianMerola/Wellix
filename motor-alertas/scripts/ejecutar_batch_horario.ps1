param(
    [Parameter(Mandatory = $true)]
    [string]$PythonExe
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$logDir = Join-Path $root "informes\logs"
$logFile = Join-Path $logDir "batch_horario.log"
$stdoutFile = Join-Path $logDir "batch_horario.stdout.tmp"
$stderrFile = Join-Path $logDir "batch_horario.stderr.tmp"
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
Set-Location $root

$inicio = Get-Date
"[$($inicio.ToString('yyyy-MM-dd HH:mm:ss'))] Inicio del batch horario." |
    Add-Content -Path $logFile -Encoding UTF8

try {
    $proceso = Start-Process -FilePath $PythonExe `
        -ArgumentList @("-m", "wellix", "ejecutar-batch", "--usuario", "tarea_horaria") `
        -WorkingDirectory $root -Wait -PassThru `
        -RedirectStandardOutput $stdoutFile -RedirectStandardError $stderrFile
    foreach ($archivo in @($stdoutFile, $stderrFile)) {
        if (Test-Path $archivo) {
            Get-Content -LiteralPath $archivo | Add-Content -Path $logFile -Encoding UTF8
            Remove-Item -LiteralPath $archivo -Force
        }
    }
    $codigo = $proceso.ExitCode
    $fin = Get-Date
    if ($codigo -ne 0) {
        "[$($fin.ToString('yyyy-MM-dd HH:mm:ss'))] Batch finalizado con error (código $codigo)." |
            Add-Content -Path $logFile -Encoding UTF8
    }
    else {
        "[$($fin.ToString('yyyy-MM-dd HH:mm:ss'))] Batch finalizado correctamente." |
            Add-Content -Path $logFile -Encoding UTF8
    }
    exit $codigo
}
catch {
    "[$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))] Error al ejecutar el batch: $_" |
        Add-Content -Path $logFile -Encoding UTF8
    foreach ($archivo in @($stdoutFile, $stderrFile)) {
        if (Test-Path $archivo) {
            Remove-Item -LiteralPath $archivo -Force
        }
    }
    exit 1
}
