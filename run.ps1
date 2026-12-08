param(
    [Parameter(Mandatory = $true)]
    [string]$ArchivePath
)

$resolvedArchive = (Resolve-Path -LiteralPath $ArchivePath -ErrorAction Stop).Path
$projectRoot = $PSScriptRoot
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"
if (Test-Path -LiteralPath $venvPython) {
    $pythonPath = $venvPython
}
else {
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCommand) {
        $pythonPath = $pythonCommand.Source
    }
}
if (-not $pythonPath) {
    throw "Python 3.10+ was not found. Install Python and retry."
}

$exitCode = 0
$previousPythonPath = $env:PYTHONPATH
$env:PYTHONPATH = Join-Path $projectRoot "src"
Push-Location $projectRoot
try {
    & $pythonPath -m cad_inspector `
        --archive $resolvedArchive `
        --recipe (Join-Path $projectRoot "config\sample_views.json") `
        --output-dir (Join-Path $projectRoot "outputs")
    $exitCode = $LASTEXITCODE
}
finally {
    Pop-Location
    $env:PYTHONPATH = $previousPythonPath
}

if ($exitCode -ne 0) {
    exit $exitCode
}

Write-Host "Upload this single image: $(Join-Path $projectRoot 'outputs\cad-inspection-summary.jpg')"
