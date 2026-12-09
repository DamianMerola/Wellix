param(
    [string]$HostAddress = "10.0.20.2",
    [string]$RedPermitida = "10.0.0.0/19",
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"
$principal = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "Ejecuta este script desde PowerShell como administrador."
}

$name = "Wellix PCP - API web LAN (10.0.0.0-19)"
$existente = Get-NetFirewallRule -DisplayName $name -ErrorAction SilentlyContinue
if ($existente) {
    $existente | Remove-NetFirewallRule
}
New-NetFirewallRule -DisplayName $name -Direction Inbound -Action Allow `
    -Protocol TCP -LocalAddress $HostAddress -LocalPort $Port `
    -RemoteAddress $RedPermitida -Profile Domain | Out-Null
Write-Output "Regla aplicada: TCP $Port desde $RedPermitida al host $HostAddress (perfil Domain)."
