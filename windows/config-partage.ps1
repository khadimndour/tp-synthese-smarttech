#Requires -RunAsAdministrator
$groupe  = "Direction"
$user    = "dgwin"
$dossier = "C:\Direction"
$partage = "Direction"

# Sécurité SMB : SMBv1 désactivé, signature obligatoire
Set-SmbServerConfiguration -EnableSMB1Protocol $false -Force
Set-SmbServerConfiguration -RequireSecuritySignature $true -Force

# Groupe et utilisateur (le mot de passe est demandé, jamais écrit ici)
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
icacls $dossier /inheritance:r /grant "Administrators:(OI)(CI)F" "${groupe}:(OI)(CI)M" | Out-Null

# Partage SMB (droits de partage + chiffrement)
if (-not (Get-SmbShare -Name $partage -ErrorAction SilentlyContinue)) {
  New-SmbShare -Name $partage -Path $dossier -FullAccess $groupe -EncryptData $true
}

# Résolution des noms glsi.lan
if (-not (Get-DnsClientNrptRule | Where-Object { $_.Namespace -contains ".glsi.lan" })) {
  Add-DnsClientNrptRule -Namespace ".glsi.lan" -NameServers "192.168.56.10"
}
Write-Host "Configuration terminée."