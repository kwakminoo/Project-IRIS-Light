param([switch]$LaunchIris)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$binary = Join-Path $projectRoot '.tmp/iris-benchmark/ollama-recovery-bin/ollama.exe'
$stateFile = Join-Path $projectRoot '.tmp/iris-benchmark/gpt-oss-128k-runtime.json'
$base = 'http://127.0.0.1:11437'
if ((Get-FileHash -LiteralPath $binary -Algorithm SHA256).Hash.ToLower() -ne '5fb90c866378d3e6e22cfb75ed342be06142161356224335c10b7d5568a79987') { throw 'Recovery binary changed; revalidate before using this profile' }
$listener = Get-NetTCPConnection -LocalPort 11437 -State Listen -ErrorAction SilentlyContinue
if ($listener) {
    $run = if (Test-Path $stateFile) { (Get-Content $stateFile -Raw | ConvertFrom-Json).evidence_directory } else { Join-Path $PSScriptRoot '131072-q8_0' }
    $expectedPid = [int](Get-Content (Join-Path $run 'server.pid'))
    if ($listener.OwningProcess -ne $expectedPid) { throw 'Port belongs to another process; no process was stopped' }
    $process = Get-CimInstance Win32_Process -Filter "ProcessId=$expectedPid"
    if ($process.ExecutablePath -ne $binary) { throw 'Running server identity differs' }
    $log = Get-Content (Join-Path $run 'server.stderr.log') -Raw
    if ($log -notmatch 'OLLAMA_KV_CACHE_TYPE:q8_0' -or $log -notmatch 'OLLAMA_CONTEXT_LENGTH:131072') { throw 'Running server settings were not verified' }
} else {
    $run = Join-Path $projectRoot ('.tmp/iris-benchmark/gpt-oss-128k/' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
    & (Join-Path $PSScriptRoot 'start-experiment.ps1') -Cache q8_0 -Context 131072 -EvidenceDirectory $run
    $deadline = (Get-Date).AddSeconds(20)
    do {
        try { $version = Invoke-RestMethod "$base/api/version"; break } catch { Start-Sleep -Milliseconds 300 }
    } while ((Get-Date) -lt $deadline)
}
$version = Invoke-RestMethod "$base/api/version"
if ($version.version -ne '0.40.15-iris-parser1') { throw 'Unexpected provider version' }
$expectedPid = [int](Get-Content (Join-Path $run 'server.pid'))
& (Join-Path $projectRoot '.venv/Scripts/python.exe') -c 'import psutil,sys; p=psutil.Process(int(sys.argv[1])); e=p.environ(); expected={"CUDA_MODULE_LOADING":"EAGER","OLLAMA_CONTEXT_LENGTH":"131072","OLLAMA_KV_CACHE_TYPE":"q8_0","OLLAMA_NUM_PARALLEL":"1","OLLAMA_MAX_LOADED_MODELS":"1","OLLAMA_NO_CLOUD":"1","OLLAMA_FLASH_ATTENTION":"1"}; assert all(e.get(k)==v for k,v in expected.items()), "Live server environment differs"' $expectedPid
if ($LASTEXITCODE -ne 0) { throw 'Server process environment check failed' }
foreach ($payload in (Get-Content (Join-Path $PSScriptRoot 'native-payloads.json') -Raw | ConvertFrom-Json)) {
    if ((Get-FileHash -LiteralPath $payload.path -Algorithm SHA256).Hash.ToLower() -ne $payload.sha256) { throw 'Native recovery payload changed' }
}
foreach ($port in 11434,11436) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
        if ((Invoke-RestMethod "http://127.0.0.1:$port/api/ps").models.Count) { throw "Another Ollama server has a loaded model: $port" }
    }
}
$loaded = Invoke-RestMethod "$base/api/ps"
if (-not $loaded.models.Count) {
    $memory = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
    if (($memory.CommitLimit - $memory.CommittedBytes) -lt 24GB) { throw 'Need 24 GiB commit headroom for cold load' }
    Invoke-RestMethod "$base/api/generate" -Method Post -ContentType 'application/json' -Body '{"model":"gpt-oss:20b","stream":false,"keep_alive":"30m"}' -TimeoutSec 240 | Out-Null
    $loaded = Invoke-RestMethod "$base/api/ps"
}
if ($loaded.models.Count -ne 1 -or $loaded.models[0].name -ne 'gpt-oss:20b' -or $loaded.models[0].context_length -ne 131072 -or $loaded.models[0].digest -ne 'f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe') { throw 'Observed model/context differs from verified profile' }
$log = Get-Content (Join-Path $run 'server.stderr.log') -Raw
if ($log -notmatch 'K \(q8_0\)' -or $log -notmatch 'V \(q8_0\)' -or $log -notmatch 'flash_attn\s+= enabled') { throw 'Actual Q8 KV / Flash Attention evidence missing' }
@{evidence_directory=$run; model='gpt-oss:20b'; allocated_context=131072; cache='q8_0'; base_url=$base} | ConvertTo-Json | Set-Content -Encoding utf8 $stateFile
Write-Output "Verified GPT-OSS 20B: $base, actual context 131072, Q8 K/V, Flash Attention."
if ($LaunchIris) {
    Push-Location $projectRoot
    try {
        # No persistent environment change: this launch is a dedicated GPT-OSS session.
        & .venv/Scripts/python.exe -c 'from iris.storage.database import Database; from iris.storage.failover_prefs import load_failover_settings; from iris.storage.model_prefs import save_selected_model; d=Database(); f=load_failover_settings(d); assert not f.enabled or not f.chain, "Disable the configured fallback chain for this local-only session"; save_selected_model(d,"gpt-oss:20b"); d.set_preference("reasoning_effort_v1:gpt-oss:20b","high"); d.close()'
        if ($LASTEXITCODE -ne 0) { throw 'Local-only application check failed' }
        $env:IRIS_OLLAMA_BASE_URL = "$base/v1"
        $env:IRIS_OLLAMA_MODEL = 'gpt-oss:20b'
        Start-Process -FilePath (Join-Path $projectRoot '.venv/Scripts/pythonw.exe') -ArgumentList '-m','iris' -WorkingDirectory $projectRoot -WindowStyle Hidden
    } finally { Pop-Location }
}
