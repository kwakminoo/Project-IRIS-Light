$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$runtimeRoot = Join-Path $projectRoot '.tmp/iris-benchmark/ollama-recovery-bin'
$profile = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'recovery-profile.json') -Raw | ConvertFrom-Json
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'environment-manifest.json') -Raw | ConvertFrom-Json
if ((Get-FileHash -LiteralPath "$runtimeRoot/ollama.exe" -Algorithm SHA256).Hash.ToLower() -ne $profile.provider_binary_sha256) { throw 'Provider binary changed; use a new profile and run.' }
foreach ($file in $manifest.native_payloads.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath $file.Name -Algorithm SHA256).Hash.ToLower() -ne $file.Value) { throw "Native payload changed: $($file.Name)" }
}
$listener = Get-NetTCPConnection -LocalPort 11436 -State Listen -ErrorAction SilentlyContinue
if ($listener) {
    $version = Invoke-RestMethod "$($profile.base_url)/api/version"
    if ($version.version -ne $profile.ollama_version) { throw 'Port 11436 belongs to a different server.' }
    Write-Output 'Verified recovery server is already listening.'
    return
}
$env:OLLAMA_HOST = '127.0.0.1:11436'
$env:OLLAMA_NUM_PARALLEL = '1'
$env:OLLAMA_MAX_LOADED_MODELS = '1'
$env:OLLAMA_CONTEXT_LENGTH = '32768'
$env:OLLAMA_KV_CACHE_TYPE = 'f16'
$env:OLLAMA_KEEP_ALIVE = '30m'
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_NOPRUNE = '1'
$env:CUDA_MODULE_LOADING = 'EAGER'
$server = Start-Process -FilePath "$runtimeRoot/ollama.exe" -ArgumentList 'serve' -WorkingDirectory $runtimeRoot -WindowStyle Hidden -RedirectStandardOutput "$PSScriptRoot/server.stdout.log" -RedirectStandardError "$PSScriptRoot/server.stderr.log" -PassThru
$server.Id | Set-Content -LiteralPath "$PSScriptRoot/server.pid"
Write-Output "Started recovery server PID $($server.Id); wait for GPU discovery before preloading."
