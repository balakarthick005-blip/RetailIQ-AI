$ErrorActionPreference = "Stop"
$folder = Join-Path $env:LOCALAPPDATA "RetailIQ"
$path = Join-Path $folder "oracle.credential.xml"
$credential = Get-Credential -UserName "RETAILIQ" -Message "Save Oracle credential for scheduled local demo (Windows user only)"
if (!$credential -or $credential.UserName.ToUpperInvariant() -ne "RETAILIQ") { throw "RETAILIQ credential required." }
New-Item -ItemType Directory -Path $folder -Force | Out-Null
$credential | Export-Clixml -LiteralPath $path
Remove-Variable credential
Write-Host "Credential saved for this Windows account on this computer. Never share the file."
