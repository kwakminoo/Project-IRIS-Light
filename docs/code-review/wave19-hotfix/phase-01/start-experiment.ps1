param(
    [ValidateSet('q4_0','q8_0','f16')][string]$Cache = 'q4_0',
    [ValidateSet(131072,98304,65536)][int]$Context = 131072,
    [string]$EvidenceDirectory = ''
)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$runtimeRoot = Join-Path $projectRoot '.tmp/iris-benchmark/ollama-recovery-bin'
$binary = Join-Path $runtimeRoot 'ollama.exe'
if ((Get-FileHash -LiteralPath $binary -Algorithm SHA256).Hash.ToLower() -ne '5fb90c866378d3e6e22cfb75ed342be06142161356224335c10b7d5568a79987') { throw 'Recovery binary changed' }
if (Get-NetTCPConnection -LocalPort 11437 -State Listen -ErrorAction SilentlyContinue) { throw 'Experiment port already occupied' }
foreach ($port in 11434,11436) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
        $loaded = Invoke-RestMethod "http://127.0.0.1:$port/api/ps"
        if ($loaded.models.Count) { throw "Another server has a loaded model: $port" }
    }
}
$memory = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
if (($memory.CommitLimit - $memory.CommittedBytes) -lt 24GB -or $memory.AvailableMBytes -lt 16384) { throw 'Need 24 GiB commit and 16 GiB available RAM before cold load' }
$run = if ($EvidenceDirectory) { $EvidenceDirectory } else { Join-Path $PSScriptRoot "$Context-$Cache" }
New-Item -ItemType Directory -Force $run | Out-Null
if (Test-Path "$run/server.stderr.log") { throw 'Do not overwrite an experiment log' }
$env:OLLAMA_HOST = '127.0.0.1:11437'
$env:OLLAMA_NUM_PARALLEL = '1'
$env:OLLAMA_MAX_LOADED_MODELS = '1'
$env:OLLAMA_CONTEXT_LENGTH = [string]$Context
$env:OLLAMA_KV_CACHE_TYPE = $Cache
$env:OLLAMA_FLASH_ATTENTION = '1'
$env:OLLAMA_KEEP_ALIVE = '30m'
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_NOPRUNE = '1'
$env:CUDA_MODULE_LOADING = 'EAGER'
$server = Start-Process -FilePath $binary -ArgumentList 'serve' -WorkingDirectory $runtimeRoot -WindowStyle Hidden -RedirectStandardOutput "$run/server.stdout.log" -RedirectStandardError "$run/server.stderr.log" -PassThru
$server.Id | Set-Content -LiteralPath "$run/server.pid"
Write-Output "Experiment server PID $($server.Id), context $Context, requested KV $Cache"
