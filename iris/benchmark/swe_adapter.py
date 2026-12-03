"""Verified repository work in a network-isolated container; official Docker grading."""
import ctypes
import json
import os
import shutil
import subprocess
import time
import uuid
import hashlib
from pathlib import Path

from .providers import LocalSession
from .core import bounded_process, classify_failure


CODING_CONTRACT = ('Work in the provided repository. Find the cause of the issue and actually modify the necessary '
    'source files. Run relevant tests where possible. Inspect the actual changes and patch. '
    'Finish with the changes and verification results supported by execution evidence.\n\n')


def coding_prompt(row):
    return CODING_CONTRACT + row['prompt']


def grade_in_linux(spec, prediction, request, work, image_id, timeout):
    name = 'iris-evaluator-' + uuid.uuid4().hex
    worker = Path(__file__).with_name('swe_linux.py').resolve()
    command = ['docker', 'run', '--rm', '--init', '-i', '--pull=never', '--name', name,
               '--network', 'none', '--memory', '1g', '--cpus', '1', '--pids-limit', '128',
               '--mount', f'type=bind,src={worker},dst=/worker.py,readonly',
               '--mount', f'type=bind,src={Path(work).resolve()},dst=/work',
               '-v', '/var/run/docker.sock:/var/run/docker.sock',
               request['profile']['swe_evaluator_image'], 'python', '/worker.py']
    payload = {'spec': spec, 'prediction': prediction, 'expected_image_id': image_id,
               'run_id': request['run_id'] + '-' + request['track'], 'timeout': timeout}
    try:
        result = bounded_process(command, input=json.dumps(payload), timeout=timeout + 30)
        (Path(work) / 'swe-evaluator.stdout.log').write_text(result.stdout, encoding='utf-8')
        (Path(work) / 'swe-evaluator.stderr.log').write_text(result.stderr, encoding='utf-8')
        if result.returncode:
            raise RuntimeError('official evaluator failed: ' + result.stderr[-6000:])
        return json.loads(result.stdout)
    finally:
        subprocess.run(['docker', 'rm', '-f', name], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=15)


def resources():
    result = {"disk_free": shutil.disk_usage(Path.cwd().anchor).free}
    if os.name == "nt":
        class Memory(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                (k, ctypes.c_ulonglong) for k in ("total_phys", "avail_phys", "total_page", "avail_page",
                                                "total_virtual", "avail_virtual", "avail_extended")]
        value = Memory()
        value.length = ctypes.sizeof(value)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value)):
            raise OSError("cannot observe Windows memory")
        result.update(ram_free=value.avail_phys, commit_free=value.avail_page)
    return result


def run(request):
    deadline = time.monotonic() + request['profile']['max_seconds']
    state = resources()
    if state["disk_free"] < 120 * 1024**3 or state.get("commit_free", 8 * 1024**3) < 8 * 1024**3:
        return {"error": "Docker environment resource gate: need 120 GiB disk and 8 GiB commit headroom",
                "resources": state, "score": None, "success": False, "calls": [], "tools": []}
    import docker
    from .core import atomic_json
    row = request["row"]
    work = Path(request["workspace"])
    client = docker.from_env()
    info = client.info()
    if info["OSType"] != "linux" or info["MemTotal"] < 16 * 1024**3:
        raise RuntimeError("Docker Linux backend needs 16 GiB RAM")
    prepared = request['profile'].get('swe_specs', {}).get(row['id'])
    if not prepared or not prepared.get('image_id'):
        raise RuntimeError('Docker official instance image/spec is not prepared')
    spec_file = Path(prepared['spec_path'])
    if hashlib.sha256(spec_file.read_bytes()).hexdigest() != prepared['spec_sha256']:
        raise RuntimeError('official evaluator specification hash changed')
    spec = json.loads(spec_file.read_text(encoding='utf-8'))
    image = client.images.get(prepared['image'])
    if image.id != prepared['image_id']:
        raise RuntimeError('Docker instance image changed since profile freeze')
    image_digest = image.attrs.get("RepoDigests", [])
    if deadline - time.monotonic() <= 600:
        return {'error': 'Docker setup time budget exceeded the grading reserve', 'score': None,
                'success': False, 'calls': [], 'tools': [], 'resources': state}
    name = "iris-bench-" + uuid.uuid4().hex
    container = client.containers.run(image.id, command="sleep infinity", name=name, detach=True,
        network_disabled=True, mem_limit="4g", nano_cpus=2_000_000_000, pids_limit=256,
        labels={"iris.benchmark": request["run_id"]}, working_dir="/testbed")
    schema = {"type": "function", "function": {"name": "run_command",
        "description": "Run a Bash command in the isolated /testbed repository. Network is disabled. Returns stdout, stderr and exit_code.",
        "parameters": {"type": "object", "properties": {"command": {"type": "string"}},
                       "required": ["command"], "additionalProperties": False}}}
    generation_profile = {**request['profile'], 'max_seconds': max(1, int(deadline - time.monotonic()) - 600)}
    session = LocalSession({"prompt": coding_prompt(row), "tools": [schema], "profile": generation_profile,
                            "base_url": request["base_url"]}, work)
    result = {"score": None, "success": False, "resources": state, "image_digest": image_digest,
              'generation_seconds_reserved': generation_profile['max_seconds'], 'grading_seconds_reserved': 600}
    def execute(name, args):
        timeout = max(1, min(90, int(session.budget.remaining_seconds())))
        process = subprocess.run(["docker", "exec", container.id, "timeout", str(timeout),
            "bash", "-lc", args["command"]], capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout + 10)
        return {"ok": process.returncode == 0, "exit_code": process.returncode,
                "stdout": process.stdout, "stderr": process.stderr}
    try:
        setup = container.exec_run(["git", "reset", "--hard", row["private"]["base_commit"]], workdir="/testbed")
        if setup.exit_code:
            raise RuntimeError("Docker repository setup failed")
        result["response"] = session.raw(execute) if request["track"] == "B" else session.iris(request["engine_python"], execute)
        patch = container.exec_run(["git", "diff", "--binary", "HEAD"], workdir="/testbed").output.decode("utf-8")
        (work / "model.patch").write_text(patch, encoding="utf-8")
        prediction = {"instance_id": row["id"], "model_name_or_path": "iris-" + request["track"], "model_patch": patch}
        atomic_json(work / "prediction.json", prediction)
    except Exception as exc:
        result["error"] = str(exc)
    finally:
        if not (work / 'model.patch').exists():
            try:
                partial = container.exec_run(['git', 'diff', '--binary', 'HEAD'], workdir='/testbed')
                (work / 'model.patch').write_bytes(partial.output)
                result['partial_patch_exit_code'] = partial.exit_code
            except Exception as exc:
                result['partial_patch_error'] = str(exc)
        container.remove(force=True)
        result.update(calls=session.calls, tools=session.tool_calls, internal_tool_calls=session.internal_tool_calls)
    if 'error' in result:
        if (classify_failure(result['error']) not in {'BUDGET_EXCEEDED', 'TIMEOUT', 'TOOL'}
                or result.get('partial_patch_exit_code') != 0):
            return result
        result['generation_error'] = result.pop('error')
        prediction = {'instance_id': row['id'], 'model_name_or_path': 'iris-' + request['track'],
                      'model_patch': (work / 'model.patch').read_text(encoding='utf-8')}
        atomic_json(work / 'prediction.json', prediction)
    # The official harness sees gold test patches only after model execution has ended.
    remaining = int(deadline - time.monotonic())
    if remaining < 1:
        raise TimeoutError('official evaluator time budget exceeded')
    value = grade_in_linux(spec, prediction, request, work, image.id, min(600, remaining))
    if not value or not value.get("completed"):
        raise RuntimeError("official evaluator did not produce a completed Docker report")
    result.update(official=value, score={"resolved": int(value["resolved"])}, success=value["resolved"])
    return result
