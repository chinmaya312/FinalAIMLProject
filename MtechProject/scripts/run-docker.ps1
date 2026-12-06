param(
    [switch]$Foreground,
    [switch]$SkipPreflight
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$composeFile = Join-Path $repoRoot "infra\docker-compose.yml"
$preflightScript = Join-Path $PSScriptRoot "preflight-check.ps1"

function Assert-Command([string]$Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command '$Name' was not found in PATH."
    }
}

function Wait-HttpOk([string]$Url, [int]$MaxAttempts = 40, [int]$DelaySeconds = 3) {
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

Assert-Command "docker"

if (-not $SkipPreflight) {
    & $preflightScript -Mode docker
}

docker info | Out-Null

if ($Foreground) {
    Write-Host "Starting Docker stack in foreground..." -ForegroundColor Cyan
    docker compose -f $composeFile up --build
    exit $LASTEXITCODE
}

Write-Host "Starting Docker stack in detached mode..." -ForegroundColor Cyan
docker compose -f $composeFile up -d --build

Write-Host "Compose status:" -ForegroundColor Cyan
docker compose -f $composeFile ps

Write-Host "Waiting for health checks..." -ForegroundColor Cyan
Wait-HttpOk -Url "http://localhost:8001/health" | Out-Null
Wait-HttpOk -Url "http://localhost:8080/api/health" | Out-Null
Wait-HttpOk -Url "http://localhost:3000" | Out-Null

Write-Host "Docker stack startup flow completed." -ForegroundColor Green
Write-Host "Use scripts/stop-docker.ps1 to stop the stack." -ForegroundColor Yellow
