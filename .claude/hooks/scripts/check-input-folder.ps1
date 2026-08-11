# SessionStart hook: surfaces any requirement files waiting in .claude/input/ that haven't been processed yet.
$ErrorActionPreference = 'SilentlyContinue'
$inputDir = Join-Path $PWD '.claude/input'
if (Test-Path $inputDir) {
    $pending = Get-ChildItem -Path $inputDir -Filter '*.md' -File | Where-Object { $_.Name -ne 'README.md' }
    if ($pending) {
        $names = ($pending | ForEach-Object { $_.Name }) -join ', '
        $message = "Pending requirement(s) in .claude/input/: $names. Run the /00-run-sdlc-workflow command or invoke the orchestrator agent to start the SDLC workflow."
        @{ systemMessage = $message } | ConvertTo-Json -Compress | Write-Output
    }
}
exit 0
