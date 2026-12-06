param(
    [string]$TransactionId = "TXN-DEMO-1001",
    [string]$Decision = "ESCALATE",
    [string]$AnalystUser = "analyst.demo"
)

$ErrorActionPreference = "Stop"

function Invoke-JsonPost([string]$Url, [hashtable]$Body) {
    return Invoke-RestMethod -Method Post -Uri $Url -ContentType "application/json" -Body ($Body | ConvertTo-Json -Depth 8)
}

function Wait-Endpoint([string]$Url, [int]$MaxAttempts = 30) {
    for ($attempt = 1; $attempt -le $MaxAttempts; $attempt++) {
        try {
            Invoke-RestMethod -Method Get -Uri $Url -TimeoutSec 5 | Out-Null
            Write-Host "[OK] $Url" -ForegroundColor Green
            return
        }
        catch {
            Start-Sleep -Seconds 2
        }
    }

    throw "Endpoint did not become available in time: $Url"
}

Write-Host "Verifying required services are up..." -ForegroundColor Cyan
Wait-Endpoint "http://localhost:8001/health"
Wait-Endpoint "http://localhost:8080/api/health"

Write-Host "Submitting screening request..." -ForegroundColor Cyan
$screenPayload = @{
    transactionId = $TransactionId
    senderName = "Acme Trading LLC"
    receiverName = "Ali Reza Holdings"
    senderCountry = "US"
    receiverCountry = "IR"
    amount = 12500
    currency = "USD"
}
$screenResult = Invoke-JsonPost -Url "http://localhost:8080/api/screening" -Body $screenPayload
$screenResult | ConvertTo-Json -Depth 8

Write-Host "Reading filtered queue (PENDING_REVIEW)..." -ForegroundColor Cyan
$pendingCases = Invoke-RestMethod -Method Get -Uri "http://localhost:8080/api/screening/cases?workflowStatus=PENDING_REVIEW"
$pendingCases | ConvertTo-Json -Depth 8

Write-Host "Submitting analyst decision..." -ForegroundColor Cyan
$decisionPayload = @{
    decision = $Decision
    analystUser = $AnalystUser
    comment = "Decision submitted by demo automation"
}
$decisionResult = Invoke-JsonPost -Url "http://localhost:8080/api/screening/cases/$TransactionId/decision" -Body $decisionPayload
$decisionResult | ConvertTo-Json -Depth 8

Write-Host "Fetching audit trail..." -ForegroundColor Cyan
$auditResult = Invoke-RestMethod -Method Get -Uri "http://localhost:8080/api/screening/cases/$TransactionId/audit"
$auditResult | ConvertTo-Json -Depth 8

Write-Host "Demo flow completed successfully." -ForegroundColor Green
