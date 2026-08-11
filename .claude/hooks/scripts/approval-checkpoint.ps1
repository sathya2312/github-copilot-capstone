# PreToolUse hook (matcher: Task): enforces mandatory human approval before SDLC phases
# that require explicit sign-off. Forces an "ask" permission decision instead of auto-approving.
$ErrorActionPreference = 'SilentlyContinue'
$stdin = [Console]::In.ReadToEnd()

$gatedAgents = @{
    'architect'          = 'Architecture Review output requires human approval before proceeding to Design Review.'
    'design-reviewer'    = 'Design Review Approved verdict requires human confirmation before proceeding to Implementation Planning.'
    'implementation-planner' = 'Implementation Plan requires human approval before development begins.'
    'code-reviewer'      = 'Implementation Review Approved verdict requires human confirmation before proceeding to Verification.'
    'test-engineer'      = 'Verification results require human confirmation before proceeding to Reporting.'
    'release-manager'    = 'Release / PR generation requires explicit human confirmation before a pull request is created.'
}

try {
    $payload = $stdin | ConvertFrom-Json
} catch {
    $payload = $null
}

$subagentType = $null
if ($payload -and $payload.tool_input -and $payload.tool_input.subagent_type) {
    $subagentType = $payload.tool_input.subagent_type
}

if ($subagentType -and $gatedAgents.ContainsKey($subagentType)) {
    $reason = $gatedAgents[$subagentType]
    $output = @{
        hookSpecificOutput = @{
            hookEventName = 'PreToolUse'
            permissionDecision = 'ask'
            permissionDecisionReason = "⚠️ APPROVAL GATE: $reason"
        }
    } | ConvertTo-Json -Depth 5 -Compress
    Write-Output $output
}
exit 0
