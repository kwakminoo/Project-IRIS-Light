# Pytest groups; live models and historical host smoke are explicit opt-ins.
param(
    [ValidateSet("fast", "documents", "impact", "product", "live", "legacy-host")]
    [string]$Group = "fast",
    [string]$ResultDirectory = ""
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $py)) { $py = "python" }
$env:PYTHONDONTWRITEBYTECODE = "1"
if ($Group -eq "legacy-host") {
    # These historical checks may contact the running app; not part of the isolated gate.
    $checks = @("iris.ui._check_iris_startup", "iris.system._check_iris_agent_engine_setup_step",
                "iris.ui._check_hermes_required", "iris.ui._check_control_scenarios", "iris.ui._check_iris_ide_companion_tile")
    foreach ($mod in $checks) {
        & $py -X utf8 -B -m $mod
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    exit 0
}
if (-not $env:QT_QPA_PLATFORM) { $env:QT_QPA_PLATFORM = "offscreen" }
if (-not $ResultDirectory) {
    $ResultDirectory = Join-Path ([System.IO.Path]::GetTempPath()) ("iris-tests-" + [guid]::NewGuid().ToString("N"))
}
New-Item -ItemType Directory -Force -Path $ResultDirectory | Out-Null
if ($Group -eq "live") {
    $env:IRIS_WAVE19_LIVE = "1"
    $env:IRIS_WAVE17_LIVE = "1"
}
$report = Join-Path $ResultDirectory ($Group + ".xml")
& $py -X utf8 -B -m pytest -m $Group -q -ra -p no:cacheprovider "--junitxml=$report"
$code = $LASTEXITCODE
Write-Host "JUnit report: $report"
# pytest's collection errors and no-tests-collected exit are failures too.
exit $code
