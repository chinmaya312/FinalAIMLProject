param(
    [ValidateSet("local", "docker", "all")]
    [string]$Mode = "all"
)

$ErrorActionPreference = "Stop"
$failed = $false

function Write-Pass([string]$Message) {
    Write-Host "[PASS] $Message" -ForegroundColor Green
}

function Write-Fail([string]$Message) {
    Write-Host "[FAIL] $Message" -ForegroundColor Red
    $script:failed = $true
}

function Write-Warn([string]$Message) {
    Write-Host "[WARN] $Message" -ForegroundColor Yellow
}

function Check-Command([string]$CommandName, [string]$DisplayName) {
    if (Get-Command $CommandName -ErrorAction SilentlyContinue) {
        Write-Pass "$DisplayName is available"
    }
    else {
        Write-Fail "$DisplayName is not available in PATH"
    }
}

function Check-Http([string]$Url, [string]$DisplayName) {
    try {
        Invoke-WebRequest -Uri $Url -Method Head -TimeoutSec 8 | Out-Null
        Write-Pass "$DisplayName is reachable"
    }
    catch {
        Write-Warn "$DisplayName is not reachable right now ($Url)"
    }
}

Write-Host "Running preflight checks in mode: $Mode" -ForegroundColor Cyan

if ($Mode -eq "local" -or $Mode -eq "all") {
    Check-Command "python" "Python"
    Check-Command "mvn" "Maven"
    Check-Command "npm" "npm"
    Check-Http "https://registry.npmjs.org" "npm registry"
    Check-Http "https://pypi.org" "PyPI"
}

if ($Mode -eq "docker" -or $Mode -eq "all") {
    Check-Command "docker" "Docker CLI"
    try {
        docker info | Out-Null
        Write-Pass "Docker daemon is running"
    }
    catch {
        Write-Fail "Docker daemon is not reachable"
    }
}

if ($failed) {
    Write-Host "Preflight completed with failures. Resolve failed checks before startup." -ForegroundColor Red
    exit 1
}

Write-Host "Preflight completed successfully." -ForegroundColor Green
