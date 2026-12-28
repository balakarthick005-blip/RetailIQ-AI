param([switch]$ExportOnly,[switch]$UseSavedCredential)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
$credentialPath = Join-Path $env:LOCALAPPDATA "RetailIQ\oracle.credential.xml"
if ($UseSavedCredential) {
    if (!(Test-Path $credentialPath)) { throw "Run save_oracle_credential.ps1 first." }
    $credential = Import-Clixml -LiteralPath $credentialPath
} else {
    $credential = Get-Credential -UserName "RETAILIQ" -Message "Enter your Oracle RETAILIQ password"
}
if (!$credential -or $credential.UserName.ToUpperInvariant() -ne "RETAILIQ") { throw "RETAILIQ credential required." }
$plain = $credential.GetNetworkCredential().Password
$oldEncoding = $OutputEncoding
$OutputEncoding = New-Object System.Text.UTF8Encoding($false)
Push-Location $root
try {
    $arguments = @("-m","etl.refresh_oracle")
    if ($ExportOnly) { $arguments += "--export-only" }
    $plain | & $python @arguments
    if ($LASTEXITCODE -ne 0) { throw "RetailIQ refresh failed (exit $LASTEXITCODE). Check output above." }
} finally {
    Pop-Location
    $OutputEncoding = $oldEncoding
    Remove-Variable plain,credential -ErrorAction SilentlyContinue
}
