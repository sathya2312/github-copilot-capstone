# PreToolUse hook: flags destructive shell commands (rm -rf, force push, hard reset) for confirmation instead of silently allowing them.
$ErrorActionPreference = 'SilentlyContinue'
$stdin = [Console]::In.ReadToEnd()
$dangerousPatterns = @('rm\s+-rf', 'Remove-Item.*-Recurse.*-Force', 'git\s+push.*--force', 'git\s+reset\s+--hard', 'git\s+clean\s+-fdx')

$blocked = $false
foreach ($pattern in $dangerousPatterns) {
    if ($stdin -match $pattern) {
        $blocked = $true
        break
    }
}

if ($blocked) {
    $output = @{
        hookSpecificOutput = @{
            hookEventName = 'PreToolUse'
            permissionDecision = 'ask'
            permissionDecisionReason = 'Command matches a destructive pattern (rm -rf / force push / hard reset). Confirm with the user before proceeding.'
        }
    } | ConvertTo-Json -Depth 5 -Compress
    Write-Output $output
}
exit 0
