#Requires -RunAsAdministrator
$groupe  = "Direction"
$user    = "dgwin"
$dossier = "C:\Direction"
$partage = "Direction"

# securite SMB : SMBv1 desactive, signature obligatoire
Set-SmbServerConfiguration -EnableSMB1Protocol $false -Force
Set-SmbServerConfiguration -RequireSecuritySignature $true -Force

# Groupe et utilisateur (le mot de passe est demande, jamais ecritt ici)
if (-not (Get-LocalGroup -Name $groupe -ErrorAction SilentlyContinue)) {
  New-LocalGroup -Name $groupe
}
if (-not (Get-LocalUser -Name $user -ErrorAction SilentlyContinue)) {
  $mdp = Read-Host "Mot de passe pour $user" -AsSecureString
  New-LocalUser -Name $user -Password $mdp -PasswordNeverExpires
}
Add-LocalGroupMember -Group $groupe -Member $user -ErrorAction SilentlyContinue

# Dossier et droits NTFS
New-Item -Path $dossier -ItemType Directory -Force | Out-Null
icacls $dossier /inheritance:r /grant "*S-1-5-32-544:(OI)(CI)F" "*S-1-5-18:(OI)(CI)F" "${groupe}:(OI)(CI)M" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "icacls a echoue" }

# Partage SMB (droits de partage + chiffrement)
if (-not (Get-SmbShare -Name $partage -ErrorAction SilentlyContinue)) {
  New-SmbShare -Name $partage -Path $dossier -FullAccess $groupe -EncryptData $true
}

# Resolution des noms glsi.lan
if (-not (Get-DnsClientNrptRule | Where-Object { $_.Namespace -contains ".glsi.lan" })) {
  Add-DnsClientNrptRule -Namespace ".glsi.lan" -NameServers "192.168.56.10"
}
# Reseau prive + pare-feu SMB
$idx = (Get-NetIPAddress -IPAddress 192.168.56.1 -ErrorAction SilentlyContinue).InterfaceIndex
if ($idx -and (Get-NetConnectionProfile -InterfaceIndex $idx -ErrorAction SilentlyContinue)) {
  Set-NetConnectionProfile -InterfaceIndex $idx -NetworkCategory Private
}
Set-NetFirewallRule -Name "FPS-SMB-In-TCP" -Enabled True -Profile Any -RemoteAddress 192.168.56.0/24
Write-Host "Configuration terminee."
