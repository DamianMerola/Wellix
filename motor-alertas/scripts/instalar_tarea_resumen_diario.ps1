$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$runner = Join-Path $PSScriptRoot "ejecutar_resumen_diario.ps1"
$python = (Get-Command python -ErrorAction Stop).Source
$taskName = "Wellix - Resumen diario de alertas"
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$sid = $identity.User.Value

$ahora = Get-Date
$proxima = $ahora.Date.AddHours(8)
if ($proxima -le $ahora) {
    $proxima = $proxima.AddDays(1)
}
$inicio = $proxima.ToString("yyyy-MM-dd'T'HH:mm:ss")
$powershell = Join-Path $PSHOME "powershell.exe"
$arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$runner`" -PythonExe `"$python`""

$xml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>Envía cada día a las 08:00 el resumen de alertas del día anterior de Wellix, agrupadas por zona.</Description>
  </RegistrationInfo>
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>$inicio</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByDay>
        <DaysInterval>1</DaysInterval>
      </ScheduleByDay>
    </CalendarTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>$sid</UserId>
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <Enabled>true</Enabled>
    <ExecutionTimeLimit>PT15M</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>$powershell</Command>
      <Arguments>$arguments</Arguments>
      <WorkingDirectory>$root</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
"@

Register-ScheduledTask -TaskName $taskName -Xml $xml -Force | Out-Null
$proximaEjecucion = (Get-ScheduledTaskInfo -TaskName $taskName).NextRunTime
Write-Output "Tarea instalada: $taskName"
Write-Output "Próxima ejecución: $proximaEjecucion (hora local del servidor)"
Write-Output "Destinatarios y SMTP: configurar WELLIX_EMAIL_TO y WELLIX_SMTP_* en .env."
Write-Output "La tarea requiere una sesión iniciada para esta cuenta y que el equipo esté encendido."
