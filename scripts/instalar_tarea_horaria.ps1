$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$runner = Join-Path $PSScriptRoot "ejecutar_batch_horario.ps1"
$python = (Get-Command python -ErrorAction Stop).Source
$taskName = "Wellix PCP - Batch horario"
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$sid = $identity.User.Value

$proxima = (Get-Date).Date.AddHours((Get-Date).Hour + 1)
$inicio = $proxima.ToString("yyyy-MM-dd'T'HH:mm:ss")
$powershell = Join-Path $PSHOME "powershell.exe"
$arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$runner`" -PythonExe `"$python`""

$xml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>Evalúa las reglas PCP de Wellix cada hora y guarda el resultado en la base configurada en .env.</Description>
  </RegistrationInfo>
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>$inicio</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByDay>
        <DaysInterval>1</DaysInterval>
      </ScheduleByDay>
      <Repetition>
        <Interval>PT1H</Interval>
        <Duration>P1D</Duration>
        <StopAtDurationEnd>false</StopAtDurationEnd>
      </Repetition>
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
    <ExecutionTimeLimit>PT2H</ExecutionTimeLimit>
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
$task = Get-ScheduledTask -TaskName $taskName
$nextRun = (Get-ScheduledTaskInfo -TaskName $taskName).NextRunTime
Write-Output "Tarea instalada: $taskName"
Write-Output "Próxima ejecución: $nextRun"
Write-Output "Python: $python"
Write-Output "Base configurada: revisar WELLIX_SQL_DATABASE en .env (no se modifica)."
Write-Output "La tarea requiere que esta cuenta tenga una sesión iniciada; el equipo debe estar encendido."
