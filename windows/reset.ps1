#Requires -RunAsAdministrator
$groupe  = "Direction"
$user    = "dgwin"
$dossier = "C:\Direction"
$partage = "Direction"

# Supprimer le partage
if (Get-SmbShare -Name $partage -ErrorAction SilentlyContinue) {
  Remove-SmbShare -Name $partage -Force
}

# Supprimer le dossier
if (Test-Path $dossier) {
  Remove-Item -Path $dossier -Recurse -Force
}

# Supprimer l'utilisateur et le groupe
if (Get-LocalUser -Name $user -ErrorAction SilentlyContinue) {
  Remove-LocalUser -Name $user
}
if (Get-LocalGroup -Name $groupe -ErrorAction SilentlyContinue) {
  Remove-LocalGroup -Name $groupe
}

# Supprimer la règle DNS
Get-DnsClientNrptRule | Where-Object { $_.Namespace -contains ".glsi.lan" } |
  ForEach-Object { Remove-DnsClientNrptRule -Name $_.Name -Force }

# Remettre la signature SMB par défaut
Set-SmbServerConfiguration -RequireSecuritySignature $false -Force

Write-Host "PC remis en état."
$idx = (Get-NetIPAddress -IPAddress 192.168.56.1 -ErrorAction SilentlyContinue).InterfaceIndex
if ($idx) { Set-NetConnectionProfile -InterfaceIndex $idx -NetworkCategory Public }