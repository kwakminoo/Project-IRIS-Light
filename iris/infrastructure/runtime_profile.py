"""Product settings and fresh evidence for the previously validated local runtime."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import subprocess
from functools import lru_cache
from urllib.parse import urlsplit


@dataclass(frozen=True)
class RuntimeProfile:
    name: str
    provider: str
    model: str
    digest: str
    provider_version: str
    binary_sha256: str
    endpoint: str
    configured_context: int
    generation_reserve: int
    safety_margin: int
    kv_cache: str
    flash_attention: bool
    parallel: int
    max_loaded_models: int
    reasoning_effort: str
    quantization: str
    cloud_fallback: bool
    cuda_module_loading: str


GPT_OSS = RuntimeProfile(
    'gpt-oss-20b-128k-q8', 'ollama', 'gpt-oss:20b',
    'f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe',
    '0.40.15-iris-parser1', '5fb90c866378d3e6e22cfb75ed342be06142161356224335c10b7d5568a79987',
    'http://127.0.0.1:11437/v1', 131072, 16384, 4096, 'q8_0', True, 1, 1,
    'high', 'MXFP4', False, 'EAGER',
)

_NATIVE_PAYLOADS = {
    'llama-server.exe': '4ca54dab7b50c93d6844513a8e7c4d5df7ae277f02b4a97d08e59f09754101f1',
    'ggml-base.dll': '5711ccc197d7e88d6e846cbb9cbede2cb3b058a3f9a34cf6fbd6b369a3171257',
    'cuda_v13/ggml-cuda.dll': '6d166ef20c898178546a941ba8ccd3190bc86c664d43860c7567cd14b0925b6b',
}

_observations: dict[tuple[str, str, str], dict] = {}


def record_observation(value: dict) -> None:
    key = (str(value.get('endpoint', '')).removesuffix('/v1').rstrip('/'),
           str(value.get('model', '')), str(value.get('session_id', '')))
    previous = _observations.get(key, {})
    _observations[key] = {**previous, ('last_request' if value.get('t') == 'model_call' else 'runtime'): dict(value)}


def observed_runtime(endpoint: str, model: str, session: str) -> dict:
    return _observations.get((endpoint.removesuffix('/v1').rstrip('/'), model, session), {})


@lru_cache(maxsize=8)
def _binary_digest(path: str, size: int, modified: int) -> str:
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def profile_for(model: str, endpoint: str | None = None) -> RuntimeProfile | None:
    if endpoint is not None:
        parsed = urlsplit(endpoint)
        if (parsed.scheme != 'http' or parsed.hostname not in {'127.0.0.1', 'localhost', '::1'}
                or parsed.port != 11437 or parsed.username or parsed.password):
            return None
    return GPT_OSS if model.lower() == GPT_OSS.model else None


def profile_endpoint(model: str, endpoint: str) -> str:
    parsed = urlsplit(endpoint)
    if (profile_for(model) and parsed.scheme == 'http'
            and parsed.hostname in {'localhost', '127.0.0.1', '::1'}
            and parsed.port == 11434 and parsed.path.rstrip('/') in {'', '/v1'}
            and not parsed.username and not parsed.password):
        return GPT_OSS.endpoint
    return endpoint


def server_environment(profile: RuntimeProfile) -> dict[str, str]:
    return {'OLLAMA_HOST': urlsplit(profile.endpoint).netloc,
            'OLLAMA_CONTEXT_LENGTH': str(profile.configured_context),
            'OLLAMA_KV_CACHE_TYPE': profile.kv_cache, 'OLLAMA_FLASH_ATTENTION': '1',
            'OLLAMA_NUM_PARALLEL': str(profile.parallel),
            'OLLAMA_MAX_LOADED_MODELS': str(profile.max_loaded_models),
            'OLLAMA_NO_CLOUD': '1', 'OLLAMA_KEEP_ALIVE': '30m',
            'CUDA_MODULE_LOADING': profile.cuda_module_loading}


def server_evidence(endpoint: str, profile: RuntimeProfile) -> dict:
    import psutil
    parsed = urlsplit(endpoint)
    if parsed.hostname not in {'127.0.0.1', 'localhost', '::1'}:
        return {'verified': False, 'reason': 'remote process environment UNKNOWN'}
    try:
        listeners = {c.pid for c in psutil.net_connections(kind='tcp')
                     if c.status == psutil.CONN_LISTEN and c.laddr.port == parsed.port and c.pid}
        if len(listeners) != 1:
            return {'verified': False, 'reason': 'listener identity UNKNOWN'}
        process = psutil.Process(listeners.pop())
        env = process.environ()
        expected = server_environment(profile)
        # Host aliases and keep-alive do not affect the validated allocation.
        expected.pop('OLLAMA_HOST')
        expected.pop('OLLAMA_KEEP_ALIVE')
        binary = Path(process.exe())
        stat = binary.stat()
        digest = _binary_digest(str(binary), stat.st_size, stat.st_mtime_ns)
        native_verified = True
        for relative, expected_hash in _NATIVE_PAYLOADS.items():
            payload = binary.parent / 'lib/ollama' / relative
            payload_stat = payload.stat()
            native_verified &= _binary_digest(str(payload), payload_stat.st_size, payload_stat.st_mtime_ns) == expected_hash
        runners = [p for p in process.children(recursive=True)
                   if p.name().lower() in {'llama-server.exe', 'llama-server'}]
        commands = [' '.join(p.cmdline()) for p in runners]
        runner_verified = len(commands) == 1 and all(flag in commands[0] for flag in (
            '-c 131072', '-np 1', '--cache-type-k q8_0', '--cache-type-v q8_0', '--flash-attn on'))
        return {'verified': native_verified and digest == profile.binary_sha256 and all(env.get(k) == v for k, v in expected.items()),
                'pid': process.pid, 'created': process.create_time(), 'binary': str(binary),
                'environment': {k: env.get(k) for k in expected}, 'runner_verified': runner_verified,
                'native_payloads_verified': native_verified}
    except (OSError, psutil.Error) as exc:
        return {'verified': False, 'reason': str(exc)}


def runtime_snapshot(client, profile: RuntimeProfile) -> dict:
    result = dict(profile=profile.name, endpoint=client.base_url, configured_context=profile.configured_context,
                  allocated_context=None, advertised_context=None, status='PROVIDER_UNREACHABLE',
                  verification='UNKNOWN', checked_at=datetime.now(timezone.utc).isoformat(),
                  kv_cache='UNKNOWN', flash_attention='UNKNOWN', parallel='UNKNOWN')
    try:
        version = client._get_json('/api/version').get('version')
        rows = client._get_json('/api/ps', include_cloud_key=False).get('models', [])
        metadata = client.show_model(profile.model)
        result['advertised_context'] = next((v for k, v in metadata.get('model_info', {}).items()
                                             if k.endswith('.context_length')), None)
        row = next((r for r in rows if r.get('name') == profile.model), None)
        allocated = row.get('context_length') if row else None
        allocated = allocated if type(allocated) is int and allocated > 0 else None
        evidence = server_evidence(client.base_url, profile)
        result.update(allocated_context=allocated, provider_version=version,
                      model_digest=row.get('digest') if row else None, server=evidence)
        if evidence.get('verified'):
            result.update(kv_cache=profile.kv_cache, flash_attention=profile.flash_attention, parallel=profile.parallel)
        identity = bool(row and row.get('digest') == profile.digest and version == profile.provider_version
                        and metadata.get('details', {}).get('quantization_level') == profile.quantization)
        verified = identity and evidence.get('verified') and evidence.get('runner_verified', False)
        result['verification'] = 'VERIFIED' if verified and allocated == profile.configured_context else 'UNKNOWN'
        result['status'] = ('MODEL_UNLOADED' if row is None else 'ALLOCATION_UNSUPPORTED' if allocated is None
                            else 'ALLOCATION_MISMATCH' if allocated != profile.configured_context
                            else 'VERIFIED' if result['verification'] == 'VERIFIED' else 'UNVERIFIED')
    except (RuntimeError, OSError, ValueError) as exc:
        result['detail'] = str(exc)
    return result


def observe_resources(endpoint: str) -> dict:
    import psutil
    from iris.benchmark.swe_adapter import resources
    from iris.infrastructure.ollama_client import OllamaClient, is_embedding_model_name
    from iris.system.ollama_server import is_ollama_running
    state = dict(resources(), training=[], observation_errors=[], other_loaded=[])
    terms = ('train.py', 'train_', 'qlora', 'accelerate launch', 'unsloth')
    for process in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            command = ' '.join(process.info['cmdline'] or [])
            if any(term in command.lower() for term in terms) and (process.info['name'] or '').lower().startswith(('python', 'accelerate')):
                state['training'].append(f'{process.pid}: {command}')
        except psutil.NoSuchProcess:
            continue
        except psutil.AccessDenied:
            state['observation_errors'].append('process observation denied')
    flags = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
    try:
        state['gpu'] = subprocess.check_output(['nvidia-smi'], text=True, timeout=10, **flags)
        if os.name == 'nt':
            listed = subprocess.check_output(['wsl', '--list', '--running', '--quiet'], timeout=10, **flags)
            for distro in listed.decode('utf-16-le').splitlines():
                distro = distro.strip('\x00 \r\n')
                if not distro:
                    continue
                output = subprocess.check_output(['wsl', '-d', distro, '--', 'sh', '-c', 'ps -ef'], timeout=15, **flags)
                state['training'].extend(f'{distro}: {line}' for line in output.decode('utf-8', errors='replace').splitlines()
                                         if any(term in line.lower() for term in terms))
    except (OSError, subprocess.SubprocessError) as exc:
        state['observation_errors'].append(str(exc))
    for port in (11434, 11436, 11437):
        if port == urlsplit(endpoint).port:
            continue
        base = f'http://127.0.0.1:{port}'
        if is_ollama_running(base):
            try:
                rows = OllamaClient(base, timeout_sec=2)._get_json('/api/ps').get('models', [])
                if any(not is_embedding_model_name(str(row.get('name', ''))) for row in rows):
                    state['other_loaded'].append(base)
            except (RuntimeError, OSError, ValueError) as exc:
                state['observation_errors'].append(str(exc))
    return state


def resource_blockers(state: dict, phase: str) -> list[str]:
    minimum = {'cold': 24, 'warm': 10, 'inference': 8}[phase]
    reasons = []
    if state.get('commit_free', 0) < minimum * 1024**3:
        reasons.append(f'MEMORY_BLOCKED: need {minimum} GiB Windows Commit headroom ({phase})')
    if phase == 'cold' and state.get('ram_free', 0) < 16 * 1024**3:
        reasons.append('MEMORY_BLOCKED: need 16 GiB available RAM')
    if state.get('training'):
        reasons.append('TRAINING_ACTIVE: ' + '; '.join(state['training']))
    if state.get('observation_errors') or not state.get('gpu'):
        reasons.append('RESOURCE_UNKNOWN: cannot verify training/GPU state')
    if state.get('other_loaded'):
        reasons.append('RESOURCE_BUSY: another Ollama server has loaded models')
    return reasons


def check_resources(endpoint: str, phase: str) -> dict:
    state = observe_resources(endpoint)
    reasons = resource_blockers(state, phase)
    if reasons:
        raise RuntimeError('; '.join(reasons))
    return state


def prepare_runtime(client, profile: RuntimeProfile) -> dict:
    directory = Path.home() / '.iris-light/runtime-profiles' / profile.name
    directory.mkdir(parents=True, exist_ok=True)
    # Same OS lock as the installer, without importing its Qt-facing dependency tree into Sidecar.
    with (directory / 'provider.lock').open('a+b') as stream:
        stream.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError('Provider preparation already in progress; retry when loading completes') from exc
        return _prepare_runtime(client, profile)


def _prepare_runtime(client, profile: RuntimeProfile) -> dict:
    from iris.system.ollama_server import ensure_ollama_running, is_ollama_running
    from iris.infrastructure.ollama_client import is_embedding_model_name
    loaded = client.loaded_context_length(profile.model)
    mismatch = loaded is not None and loaded != profile.configured_context
    check_resources(client.base_url, 'warm' if loaded and not mismatch else 'cold')
    if not is_ollama_running(client.base_url):
        if client.base_url.rstrip('/') != profile.endpoint.removesuffix('/v1'):
            raise RuntimeError('Custom Provider unavailable; automatic setup is limited to the profile endpoint')
        binary = Path(__file__).resolve().parents[2] / '.tmp/iris-benchmark/ollama-recovery-bin/ollama.exe'
        if not binary.is_file() or hashlib.sha256(binary.read_bytes()).hexdigest() != profile.binary_sha256:
            raise RuntimeError('Validated Provider binary unavailable or changed; setup required')
        if not ensure_ollama_running(client.base_url, executable=str(binary), environment=server_environment(profile)):
            raise RuntimeError('Validated Provider could not start')
    evidence = server_evidence(client.base_url, profile)
    if not evidence.get('verified'):
        raise RuntimeError('Provider runtime environment is unverified; existing server was not changed')
    version = client._get_json('/api/version').get('version')
    if any(row.get('name') != profile.model and not is_embedding_model_name(str(row.get('name', '')))
           for row in client._get_json('/api/ps').get('models', [])):
        raise RuntimeError('RESOURCE_BUSY: selected Provider is serving another model')
    models = client.list_models()
    if version != profile.provider_version or not any(m.name == profile.model and m.digest == profile.digest for m in models):
        raise RuntimeError('Validated model digest or Provider version changed')
    if mismatch:
        client.ensure_loaded_context(profile.model, requested=profile.configured_context)
    else:
        client.ensure_loaded_context(profile.model)
    check_resources(client.base_url, 'inference')
    snapshot = runtime_snapshot(client, profile)
    if snapshot['status'] != 'VERIFIED':
        raise RuntimeError('Runtime allocation verification failed: ' + snapshot['status'])
    return snapshot
