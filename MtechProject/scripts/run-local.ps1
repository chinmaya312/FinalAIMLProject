param(
    [switch]$SkipInstall,
    [switch]$SkipPreflight
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$mlDir = Join-Path $repoRoot "ml-service"
$backendDir = Join-Path $repoRoot "backend"
$frontendDir = Join-Path $repoRoot "frontend"
$preflightScript = Join-Path $PSScriptRoot "preflight-check.ps1"

function Assert-Command([string]$Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command '$Name' was not found in PATH."
    }
}

function Wait-HttpOk([string]$Url, [int]$MaxAttempts = 30, [int]$DelaySeconds = 2) {
    for ($attempt = 1; $attempt -le $MaxAttempts; $attempt++) {
        try {
            Invoke-RestMethod -Uri $Url -TimeoutSec 5 | Out-Null
            Write-Host "[OK] $Url" -ForegroundColor Green
            return $true
        }
        catch {
            Start-Sleep -Seconds $DelaySeconds
        }
    }

    Write-Host "[WARN] Service did not become healthy in time: $Url" -ForegroundColor Yellow
    return $false
}

Assert-Command "python"
Assert-Command "mvn"
Assert-Command "npm"

if (-not $SkipPreflight) {
    & $preflightScript -Mode local
}

if (-not $SkipInstall) {
    Write-Host "Installing local dependencies in separate terminals..." -ForegroundColor Cyan
}

$mlCommand = @"
Set-Location '$mlDir'
if (-not (Test-Path '.venv')) { python -m venv .venv }
.\.venv\Scripts\Activate.ps1
if (-not $SkipInstall) { pip install -r requirements.txt }
uvicorn app.main:app --reload --port 8001
"@

$backendCommand = @"
Set-Location '$backendDir'
mvn spring-boot:run
"@

$frontendCommand = @"
Set-Location '$frontendDir'
if (-not $SkipInstall) { npm install }
npm start
"@

Start-Process powershell -ArgumentList "-NoExit", "-Command", $mlCommand | Out-Null
Start-Process powershell -ArgumentList "-NoExit", "-Command", $backendCommand | Out-Null
Start-Process powershell -ArgumentList "-NoExit", "-Command", $frontendCommand | Out-Null

Write-Host "Started ML service, backend, and frontend in new terminals." -ForegroundColor Cyan
Write-Host "Waiting for health checks..." -ForegroundColor Cyan

Wait-HttpOk -Url "http://localhost:8001/health" | Out-Null
Wait-HttpOk -Url "http://localhost:8080/api/health" | Out-Null
Wait-HttpOk -Url "http://localhost:3000" | Out-Null

Write-Host "Local stack startup flow completed." -ForegroundColor Green
Write-Host "To stop services, close the spawned PowerShell windows." -ForegroundColor Yellow
