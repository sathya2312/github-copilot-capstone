# PostToolUse hook: appends a lightweight trace line whenever a file under .github/artifacts/ is created or edited.
$ErrorActionPreference = 'SilentlyContinue'
$stdin = [Console]::In.ReadToEnd()
if ($stdin -match '\.github[\\/]artifacts[\\/]') {
    $logDir = Join-Path $PWD '.github/workflow-runs'
    if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
    $traceFile = Join-Path $logDir 'artifact-change.log'
    $timestamp = (Get-Date).ToString('o')
    Add-Content -Path $traceFile -Value "$timestamp`t$stdin"
}
exit 0
