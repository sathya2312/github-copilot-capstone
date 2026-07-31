# SessionStart hook: surfaces any requirement files waiting in .github/input/ that haven't been processed yet.
$ErrorActionPreference = 'SilentlyContinue'
$inputDir = Join-Path $PWD '.github/input'
if (Test-Path $inputDir) {
    $pending = Get-ChildItem -Path $inputDir -Filter '*.md' -File | Where-Object { $_.Name -ne 'README.md' }
    if ($pending) {
        $names = ($pending | ForEach-Object { $_.Name }) -join ', '
        $message = "Pending requirement(s) in .github/input/: $names. Run the 00-run-sdlc-workflow prompt or invoke the orchestrator agent to start the SDLC workflow."
        @{ systemMessage = $message } | ConvertTo-Json -Compress | Write-Output
    }
}
exit 0
