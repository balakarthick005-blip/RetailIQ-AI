# Starts local services only. Does not refresh data, send emails, or publish n8n.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
if (!(Test-Path -LiteralPath $python)) { throw "Project .venv not found. Restore the working environment first." }

function Test-Port([int]$port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try { $client.Connect("127.0.0.1",$port); return $true }
    catch { return $false }
    finally { $client.Dispose() }
}
function Test-RetailApi {
    try {
        $doc = Invoke-RestMethod -Uri "http://127.0.0.1:8001/openapi.json" -TimeoutSec 3
        return ($doc.info.title -eq "RetailIQ Automation API")
    } catch { return $false }
}
if (Test-Port 8001) {
    if (!(Test-RetailApi)) { throw "Port 8001 belongs to another service or RetailIQ is still starting. Inspect before proceeding." }
    Write-Host "RetailIQ API already running."
} else {
    $p = Start-Process -FilePath $python -WorkingDirectory $root -ArgumentList @("-m","uvicorn","backend.api:app","--host","0.0.0.0","--port","8001") -PassThru
    Write-Host "FastAPI process started, PID $($p.Id)"
    $ready = $false
    for ($i=0; $i -lt 20; $i++) {
        if (Test-RetailApi) { $ready=$true; break }
        if ($p.HasExited) { throw "FastAPI exited. Check its console." }
        Start-Sleep -Seconds 1
    }
    if (!$ready) { throw "API not ready. Check its console before retrying." }
}
if (Test-Port 8501) { Write-Host "Port 8501 occupied; leaving existing dashboard/service untouched." }
else {
    $p = Start-Process -FilePath $python -WorkingDirectory $root -ArgumentList @("-m","streamlit","run","dashboard/app.py","--server.address","127.0.0.1","--server.port","8501") -PassThru
    Write-Host "Dashboard process started, PID $($p.Id)"
}
try {
    if (!(Get-Command docker -ErrorAction SilentlyContinue)) { throw "Docker CLI not found" }
    & docker info --format "{{.ServerVersion}}" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Docker Desktop is not ready" }
    $state = & docker inspect --format "{{.State.Running}}" n8n 2>$null
    if ($LASTEXITCODE -ne 0) { throw "Existing n8n container not found; do not create a new container over the old one." }
    if ($state -eq "false") {
        & docker start n8n
        if ($LASTEXITCODE -ne 0) { throw "Unable to start existing n8n container" }
    } else { Write-Host "n8n already running." }
} catch { Write-Warning $_.Exception.Message }
Write-Host "Dashboard: http://127.0.0.1:8501"
Write-Host "API: http://127.0.0.1:8001/docs"
Write-Host "n8n: http://127.0.0.1:5678"
Write-Host "No report was sent by this script. Keep services local."
