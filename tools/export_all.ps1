$ErrorActionPreference = 'Stop'
try {
    $repoRoot = Split-Path -Parent $PSScriptRoot
    $pythonPath = Join-Path $repoRoot '.venv/Scripts/python.exe'
    if (Test-Path -LiteralPath $pythonPath) {
        & $pythonPath (Join-Path $PSScriptRoot 'kicad_runner.py') export_all @args
    } else {
        & py -3 (Join-Path $PSScriptRoot 'kicad_runner.py') export_all @args
    }
    exit $LASTEXITCODE
} catch {
    Write-Output ('FAIL: ' + $_.Exception.Message)
    exit 1
}
