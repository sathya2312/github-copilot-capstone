param(
    [Parameter(Mandatory = $true)]
    [string]$Requirement,

    [string]$Command = "Execute Agentic SDLC Workflow"
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
$srcPath = Join-Path $repoRoot "src"

if ([string]::IsNullOrWhiteSpace($env:PYTHONPATH)) {
    $env:PYTHONPATH = $srcPath
} else {
    $env:PYTHONPATH = "$srcPath;$env:PYTHONPATH"
}

python -m agentic_sdlc.dispatcher --command "$Command" --requirement "$Requirement" --repo-root "$repoRoot"
