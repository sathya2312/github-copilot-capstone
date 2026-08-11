# Confluence MCP Health Check
# Verifies: (1) MCP server starts correctly, (2) Confluence authentication succeeds, (3) a test page can be created.
# Run: .\mcp\scripts\confluence-health-check.ps1
# Credentials are prompted interactively - they are NEVER written to disk, printed to output, or stored in this file.

param(
    [switch]$SkipPageCreation
)

$ErrorActionPreference = 'Continue'
$PASS  = "[PASS]"
$FAIL  = "[FAIL]"
$SKIP  = "[SKIP]"

Write-Host "`n=== Confluence MCP Health Check ===" -ForegroundColor Cyan
Write-Host "Verifying: server reachable | auth valid | page creation`n"

# ---------------------------------------------------------------------------
# CHECK 1: MCP server process starts without error
# ---------------------------------------------------------------------------
Write-Host "--- Check 1: MCP server reachable ---"
$mcpHelp = python -m uv tool run mcp-atlassian --help 2>&1
if ($LASTEXITCODE -eq 0 -or ($mcpHelp -match "Usage: mcp-atlassian")) {
    Write-Host "$PASS  mcp-atlassian starts successfully (python -m uv tool run mcp-atlassian)" -ForegroundColor Green
    $check1 = $true
} else {
    Write-Host "$FAIL  mcp-atlassian failed to start. Output:" -ForegroundColor Red
    Write-Host ($mcpHelp | Out-String)
    $check1 = $false
}

# ---------------------------------------------------------------------------
# Collect credentials - interactive prompts, never echoed to terminal
# ---------------------------------------------------------------------------
Write-Host "`n--- Credentials required for checks 2 and 3 ---"
Write-Host "Credentials are entered interactively and are NOT written to any file."
$confUrl   = Read-Host "Confluence base URL (e.g. https://yourteam.atlassian.net)"
$confUser  = Read-Host "Confluence username / email"
$confToken = Read-Host "Confluence API token" -AsSecureString

# Convert the SecureString to a plain string only in-memory for the API call
$bstr      = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($confToken)
$plainToken = [Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)

$authHeader = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("${confUser}:${plainToken}"))
$headers = @{ Authorization = "Basic $authHeader"; "Content-Type" = "application/json" }

# ---------------------------------------------------------------------------
# CHECK 2: Authentication - GET /rest/api/user/current
# ---------------------------------------------------------------------------
Write-Host "`n--- Check 2: Confluence authentication ---"
try {
    $userUrl = $confUrl.TrimEnd('/') + "/rest/api/user/current"
    $resp = Invoke-RestMethod -Uri $userUrl -Headers $headers -Method GET -ErrorAction Stop
    Write-Host "$PASS  Authentication successful. Logged in as: $($resp.displayName) ($($resp.emailAddress))" -ForegroundColor Green
    $check2 = $true
} catch {
    Write-Host "$FAIL  Authentication failed: $($_.Exception.Message)" -ForegroundColor Red
    $check2 = $false
}

# ---------------------------------------------------------------------------
# CHECK 3: Page creation - POST /rest/api/content (skippable)
# ---------------------------------------------------------------------------
Write-Host "`n--- Check 3: Page creation ---"
if ($SkipPageCreation) {
    Write-Host "$SKIP  Page creation skipped (-SkipPageCreation flag set)"
    $check3 = $null
    $pageId = "skipped"
    $pageUrl = "skipped"
} elseif (-not $check2) {
    Write-Host "$SKIP  Page creation skipped because authentication failed"
    $check3 = $null
    $pageId = "skipped"
    $pageUrl = "skipped"
} else {
    $spaceKey = Read-Host "Confluence space key to create the test page in (e.g. SDLC)"
    $body = [ordered]@{
        type  = "page"
        title = "MCP Health Check - $(Get-Date -Format 'yyyy-MM-ddTHH:mm:ssZ')"
        space = [ordered]@{ key = $spaceKey }
        body  = [ordered]@{
            storage = [ordered]@{
                value          = "<p>Automated health check page created by confluence-health-check.ps1. Safe to delete.</p>"
                representation = "storage"
            }
        }
    }
    $body = $body | ConvertTo-Json -Depth 5

    try {
        $createUrl = $confUrl.TrimEnd('/') + "/rest/api/content"
        $created   = Invoke-RestMethod -Uri $createUrl -Headers $headers -Method POST -Body $body -ErrorAction Stop
        $pageId  = $created.id
        $pageUrl = $confUrl.TrimEnd('/') + "/wiki/spaces/$spaceKey/pages/$pageId"
        Write-Host "$PASS  Test page created successfully." -ForegroundColor Green
        Write-Host "       Page ID  : $pageId"
        Write-Host "       Page URL : $pageUrl"
        Write-Host "       The page is left in Confluence - delete it manually when done."
        $check3 = $true
    } catch {
        Write-Host "$FAIL  Page creation failed: $($_.Exception.Message)" -ForegroundColor Red
        $check3 = $false
        $pageId  = "failed"
        $pageUrl = "failed"
    }
}

# ---------------------------------------------------------------------------
# Write publication metadata to .github/workflow-runs/
# ---------------------------------------------------------------------------
$runDir  = Join-Path $PSScriptRoot '..\..\workflow-runs'
if (-not (Test-Path $runDir)) { New-Item -ItemType Directory -Path $runDir -Force | Out-Null }
$outFile = Join-Path $runDir "health-check-$(Get-Date -Format 'yyyyMMddTHHmmss').json"
$publicationStatus = if ($check3 -eq $true) { "published" } elseif ($check3 -eq $false) { "failed" } else { "skipped" }
$metadata = @{
    run_type         = "health_check"
    executed_at      = (Get-Date).ToUniversalTime().ToString("o")
    checks           = @{
        server_reachable          = $check1
        authentication_successful = $check2
        page_creation_successful  = $check3
    }
    page = @{
        page_id            = $pageId
        page_url           = $pageUrl
        published_at       = (Get-Date).ToUniversalTime().ToString("o")
        publication_status = $publicationStatus
    }
} | ConvertTo-Json -Depth 5
$metadata | Set-Content -Path $outFile -Encoding UTF8

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
Write-Host "`n=== Summary ==="
$allPassed = $check1 -and $check2 -and ($check3 -ne $false)
if ($allPassed) {
    Write-Host "All checks passed." -ForegroundColor Green
} else {
    Write-Host "One or more checks failed - see output above." -ForegroundColor Red
}
Write-Host "Metadata written to: $outFile"
$plainToken = $null   # clear from memory

exit $(if ($allPassed) { 0 } else { 1 })
