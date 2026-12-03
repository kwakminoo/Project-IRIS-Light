"""Sequential CLI: python -m iris.benchmark.runner --help."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .core import RunStore, atomic_json, classify_failure, select_tasks, bounded_process
from .datasets import model_input, summarize, supported_category
from .providers import LocalSession

ROOT = Path(__file__).resolve().parents[2]
INITIAL = {"ifeval": 30, "bfcl": 50, "tau2": 15, "swebench": 5}


def code_version():
    value = hashlib.sha256()
    for directory in (ROOT / "iris", ROOT / "vendor/iris-agent-core"):
        for file in sorted(directory.rglob("*.py")):
            value.update(str(file.relative_to(ROOT)).encode())
            value.update(file.read_bytes())
    return value.hexdigest()


def source_tree_version(root):
    value = hashlib.sha256()
    for directory, children, files in os.walk(root):
        children[:] = sorted(d for d in children if d not in {'venv', '.git', '__pycache__'})
        for name in sorted(files):
            if name.endswith('.py'):
                file = Path(directory) / name
                value.update(str(file.relative_to(root)).encode())
                value.update(file.read_bytes())
    return value.hexdigest()


def official(python, request, timeout=120):
    env = {k: v for k, v in os.environ.items()
           if not any(s in k.upper() for s in ("API_KEY", "TOKEN", "SECRET", "PASSWORD"))}
    env.update(PYTHONUTF8="1", PYTHON_DOTENV_DISABLED="1", HF_HUB_DISABLE_TELEMETRY="1")
    result = bounded_process([str(python), "-m", "iris.benchmark.official"], input=json.dumps(request),
                             cwd=ROOT, env=env, timeout=timeout)
    if request.get('workspace'):
        work = Path(request['workspace'])
        (work / 'official.stdout.log').write_text(result.stdout, encoding='utf-8')
        (work / 'official.stderr.log').write_text(result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError("official evaluator failed: " + result.stderr[-6000:])
    return json.loads(result.stdout)


def make_plan(datasets):
    plans = {}
    for benchmark, rows in datasets.items():
        smoke = ([select_tasks([r for r in rows if r['category'] == category], 1)[0]
                  for category in ('simple_python', 'multi_turn_base', 'memory_kv')] if benchmark == "bfcl"
                 else select_tasks(rows, 3 if benchmark == 'tau2' else 1))
        remaining = [r for r in rows if r["id"] not in {t["id"] for t in smoke}]
        initial = select_tasks(remaining, INITIAL[benchmark])
        plans[benchmark] = {"smoke": [r["id"] for r in smoke], "initial": [r["id"] for r in initial],
                            "full": [r["id"] for r in select_tasks(rows, len(rows))]}
    return plans


def validate_plan(datasets, plan):
    if not isinstance(plan, dict) or not plan or set(plan) - set(datasets):
        raise ValueError('unknown or empty benchmark plan')
    for benchmark, ids in plan.items():
        if (not isinstance(ids, list) or not ids or any(not isinstance(i, str) for i in ids)
                or len(ids) != len(set(ids)) or set(ids) - {r['id'] for r in datasets[benchmark]}):
            raise ValueError('unknown, empty or duplicate task IDs: ' + benchmark)
    return plan


def report(store):
    rows = store.results()
    summary = summarize(rows)
    atomic_json(store.root / "summary.json", summary)
    with (store.root / "results.jsonl").open("w", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    with (store.root / "summary.csv").open("w", encoding="utf-8-sig", newline="") as out:
        fields = list(dict.fromkeys(key for row in summary for key in row))
        writer = csv.DictWriter(out, fieldnames=fields)
        writer.writeheader()
        for row in summary:
            writer.writerow({k: json.dumps(v) if isinstance(v, dict) else v for k, v in row.items()})


def run_item(args, benchmark, row, track, profile, work):
    start = time.monotonic()
    result = {"benchmark": benchmark, "track": track, "task_id": row["id"], "category": row["category"],
              "run_id": args.run_id, "stage": args.stage, "score": None, "success": False,
              "failure_type": None, "status": "NOT_RUN", "retried": False,
              "model": profile["model"], "model_digest": profile["model_digest"], "profile": profile,
              "source_revision": args.sources_manifest[benchmark]["revision"], "code_version": args.code_version}
    calls, tools, session = [], [], None
    try:
        from .swe_adapter import resources
        result['resources'] = resources()
        health = subprocess.run(['nvidia-smi', '--query-gpu=temperature.gpu,memory.used,memory.total,utilization.gpu',
                                 '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=10)
        if health.returncode or not health.stdout.strip():
            raise RuntimeError('Provider GPU health is unavailable')
        result['gpu_observation'] = health.stdout.strip()
        if any(int(line.split(',')[0]) >= 90 for line in health.stdout.splitlines()):
            raise RuntimeError('Provider GPU temperature reached 90 C')
        if not supported_category(benchmark, row["category"]):
            result.update(status="BLOCKED", failure_type="ENVIRONMENT",
                          error="Official web service or vector encoder is unavailable inside the local-only boundary")
            return result
        if shutil.disk_usage(work.anchor).free < 5 * 1024**3:
            raise RuntimeError("disk space below 5 GiB safety reserve")
        if benchmark in {"bfcl", "tau2", "swebench"}:
            value = official(args.eval_python, {"action": benchmark, "row": row, "profile": profile,
                "base_url": profile["base_url"], "track": track, "workspace": str(work),
                "engine_python": str(args.engine_python), "run_id": args.run_id}, timeout=profile["max_seconds"] + 90)
            calls, tools = value.pop("calls", []), value.pop("tools", [])
            result.update(value)
            if 'error' in value:
                raise RuntimeError(value['error'] or 'benchmark adapter failed without an error message')
        else:
            task = {**model_input(row), "profile": profile, "base_url": profile["base_url"],
                    "single_call": benchmark == "bfcl"}
            session = LocalSession(task, work)
            response = session.raw() if track == "B" else session.iris(args.engine_python,
                lambda name, params: {"ok": True, "recorded": True, "note": "AST-only category; no execution environment"})
            result["response"] = response
            value = official(args.eval_python, {"action": "score", "benchmark": benchmark, "row": row,
                             "response": response, "sources": str(args.sources)})
            result.update(value)
        result["status"] = "PASS" if result["success"] else "FAIL"
        result["failure_type"] = None if result["success"] else "MODEL"
    except Exception as exc:
        kind = classify_failure(exc)
        if args.stage == 'essential':
            kind = {'TIMEOUT': 'BUDGET_EXCEEDED', 'TOOL': 'MODEL', 'UNVERIFIED': 'SYSTEM'}.get(kind, kind)
        result.update(status='FAIL' if kind == 'MODEL' else 'BLOCKED', error=str(exc), failure_type=kind)
    finally:
        if session is not None:
            calls, tools = session.calls, session.tool_calls
            result['internal_tool_calls'] = session.internal_tool_calls
        internal = len(result.get('internal_tool_calls', []))
        rejected = sum(c.get('outcome') == 'rejected_by_native_grant' for c in result.get('internal_tool_calls', []))
        all_calls = calls + result.get('simulator_calls', []) + result.get('judge_calls', [])
        inference_seconds = sum(c['elapsed_seconds'] for c in calls)
        generated = sum(c['generated_tokens'] or 0 for c in calls)
        result.update(calls=calls, tools=tools, model_calls=len(calls), tool_calls=len(tools) + internal,
                      tool_success=sum(t["ok"] for t in tools), tool_failure=sum(not t["ok"] for t in tools) + rejected,
                      tool_result_unverified=internal - rejected, inference_seconds=inference_seconds,
                      generation_tokens_per_request_second=generated / inference_seconds if inference_seconds else None,
                      total_model_calls=len(all_calls),
                      total_input_tokens=sum(c['input_tokens'] for c in all_calls) if all_calls and all(c.get('input_tokens') is not None for c in all_calls) else None,
                      total_generated_tokens=sum(c['generated_tokens'] for c in all_calls) if all_calls and all(c.get('generated_tokens') is not None for c in all_calls) else None,
                      elapsed_seconds=time.monotonic() - start,
                      input_tokens=sum(c["input_tokens"] for c in calls) if calls and all(c.get("input_tokens") is not None for c in calls) else None,
                      generated_tokens=sum(c["generated_tokens"] for c in calls) if calls and all(c.get("generated_tokens") is not None for c in calls) else None,
                      cached_tokens=sum(c['cached_tokens'] for c in calls) if calls and all(c.get('cached_tokens') is not None for c in calls) else None,
                      peak_vram_mib=None,
                      finish_reasons=[c["finish_reason"] for c in calls],
                      provider_errors=[c["provider_error"] for c in all_calls if c.get("provider_error")],
                      context_overflow=result["failure_type"] == "CONTEXT")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--stage", choices=("smoke", "initial", "full", "essential"), default="smoke")
    parser.add_argument('--plan', type=Path, help='Frozen essential benchmark ID/cohort selection')
    parser.add_argument('--prepare-only', action='store_true', help='Freeze manifest without inference')
    parser.add_argument("--benchmarks", nargs="+", choices=tuple(INITIAL), default=list(INITIAL))
    parser.add_argument("--tracks", nargs="+", choices=("B", "C"), default=["B", "C"])
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--sources", type=Path, default=ROOT / ".tmp/iris-benchmark/sources")
    parser.add_argument("--datasets", type=Path, default=ROOT / ".tmp/iris-benchmark/datasets")
    parser.add_argument("--output", type=Path, default=ROOT / ".tmp/iris-benchmark/runs")
    parser.add_argument("--eval-python", type=Path, default=ROOT / ".tmp/iris-benchmark/venv/Scripts/python.exe")
    parser.add_argument("--engine-python", type=Path)
    parser.add_argument("--time-budget", type=int, default=7 * 3600)
    parser.add_argument("--task-ids", nargs="*")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--allow-pilot", action="store_true", help="Run observed-profile pilot; does not grant formal readiness")
    args = parser.parse_args()
    if not args.run_id or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in args.run_id):
        parser.error("run ID must be a plain identifier")
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    from iris.runtime.benchmark_profile import assert_profile_runtime, assert_sampling_ready
    assert_profile_runtime(profile)
    if args.stage == "full" or not args.allow_pilot:
        assert_sampling_ready(profile)
        if (profile.get("max_loaded_models") != 1 or profile.get('keep_alive_default') != '30m'
                or not profile.get("formal_ready")):
            raise RuntimeError("FORMAL_READY is not satisfied")
    if args.engine_python is None:
        from iris.engine._home import engine_python
        from iris.infrastructure.agent_runtime import iris_agent_home
        args.engine_python = engine_python(iris_agent_home())
        if args.engine_python is None:
            raise RuntimeError("Installed IRIS Core Python is unavailable")
    args.code_version = code_version()
    args.sources_manifest = json.loads((ROOT / "docs/code-review/wave19/dataset-sources.json").read_text(encoding="utf-8"))
    for benchmark, folder in {'bfcl': 'bfcl', 'tau2': 'tau2-original', 'swebench': 'swebench-verified'}.items():
        actual = subprocess.check_output(['git', '-C', str(args.sources / folder), 'rev-parse', 'HEAD'], text=True).strip()
        if actual != args.sources_manifest[benchmark]['revision']:
            raise RuntimeError('official source revision changed: ' + benchmark)
        subprocess.run(['git', '-C', str(args.sources / folder), 'diff', '--exit-code', '--quiet'], check=True)
    package_versions = subprocess.check_output([str(args.eval_python), '-c',
        'import importlib.metadata as m; print("\\n".join(sorted(str(d.metadata["Name"])+"=="+d.version for d in m.distributions())))'],
        text=True, encoding='utf-8').splitlines()
    core_packages = subprocess.check_output([str(args.engine_python), '-c',
        'import importlib.metadata as m; print("\\n".join(sorted(str(d.metadata["Name"])+"=="+d.version for d in m.distributions())))'],
        text=True, encoding='utf-8').splitlines()
    source_hashes, datasets = {}, {}
    dataset_manifest = json.loads((args.datasets / "manifest.json").read_text(encoding="utf-8"))
    for benchmark in INITIAL:
        file = args.datasets / (benchmark + ".json")
        source_hashes[benchmark] = hashlib.sha256(file.read_bytes()).hexdigest()
        if source_hashes[benchmark] != dataset_manifest["files"][file.name]["sha256"]:
            raise RuntimeError("dataset revision changed")
        datasets[benchmark] = json.loads(file.read_text(encoding="utf-8"))
    plans = make_plan(datasets)
    selection = None
    if args.stage == 'essential':
        if args.plan is None:
            parser.error('essential evaluation requires --plan')
        selection = json.loads(args.plan.read_text(encoding='utf-8'))
        for benchmark, ids in validate_plan(datasets, selection['benchmarks']).items():
            plans[benchmark]['essential'] = ids
        if any('essential' not in plans[b] for b in args.benchmarks):
            parser.error('essential plan does not cover requested benchmarks')
    if set(args.task_ids or []) - {i for b in args.benchmarks for i in plans[b][args.stage]}:
        parser.error('task IDs must belong to the frozen plan for the selected stage and benchmarks')
    profiles = {name: {**profile, **limits} for name, limits in {
        "ifeval": {"max_model_calls": 8, "max_tool_calls": 0, "max_seconds": 300},
        "bfcl": {"max_model_calls": 40, "max_tool_calls": 64, "max_seconds": 600, "max_total_generation_tokens": 131072},
        "tau2": {"max_model_calls": 60, "max_tool_calls": 80, "max_seconds": 900, "max_total_generation_tokens": 262144},
        "swebench": {"max_model_calls": 60, "max_tool_calls": 80, "max_seconds": 1800, "max_total_generation_tokens": 262144},
    }.items()}
    manifest = {"run_id": args.run_id, "profiles": profiles, "plans": plans,
                "dataset_hashes": source_hashes, "dataset_manifest": dataset_manifest,
                "source_revisions": args.sources_manifest, "code_version": args.code_version,
                "installed_core_sha256": source_tree_version(args.engine_python.resolve().parents[2]),
                'official_source_sha256': {b: source_tree_version(args.sources / folder) for b, folder in
                    {'ifeval': 'ifeval', 'bfcl': 'bfcl', 'tau2': 'tau2-original', 'swebench': 'swebench-verified'}.items()},
                "evaluation_packages": package_versions,
                'engine_packages': core_packages,
                "engine_python": str(args.engine_python), "evaluation_python": str(args.eval_python),
                "formal": False if args.allow_pilot else True}
    if args.stage == 'essential':
        manifest.update(selection=selection, time_budget_seconds=args.time_budget, stage='essential')
        if profile['iris_code_version'] != args.code_version:
            raise RuntimeError('frozen essential profile source hash changed')
    with RunStore(args.output / args.run_id, manifest, resume=args.resume) as store:
        if args.prepare_only:
            report(store)
            print('Manifest frozen without inference: ' + str(store.root / 'manifest.json'))
            return
        if args.stage == 'full' and any(not store.completed(b, t, i)
                for b in args.benchmarks for t in args.tracks for i in plans[b]['initial']):
            raise RuntimeError('full evaluation requires the initial stage to be completed')
        state_file = store.root / "time.json"
        state = json.loads(state_file.read_text()) if state_file.exists() else {'elapsed_seconds': 0}
        elapsed = state['elapsed_seconds']
        if state.get('inflight_started'):
            elapsed += max(0, time.time() - state['inflight_started'])
        started = time.monotonic()
        selected = {b: [next(r for r in datasets[b] if r["id"] == task_id) for task_id in plans[b][args.stage]
                        if not args.task_ids or task_id in args.task_ids] for b in args.benchmarks}
        order = ([(i, b, tasks) for b, tasks in selected.items() for i in range(len(tasks))]
                 if args.stage == 'essential' else
                 [(i, b, tasks) for i in range(max(map(len, selected.values()), default=0))
                  for b, tasks in selected.items()])
        for index, benchmark, tasks in order:
            if index >= len(tasks):
                continue
            for track in args.tracks if index % 2 == 0 else list(reversed(args.tracks)):
                row = tasks[index]
                if store.completed(benchmark, track, row["id"]):
                    continue
                if elapsed + time.monotonic() - started + profiles[benchmark]["max_seconds"] > args.time_budget:
                    report(store)
                    atomic_json(state_file, {"elapsed_seconds": elapsed + time.monotonic() - started})
                    print("Time reserve exhausted; completed items are durable. Resume with the same run ID.")
                    return
                task_work = store.root / "work" / hashlib.sha256((benchmark + track + row["id"]).encode()).hexdigest()
                attempt = len(list(task_work.glob('attempt-*'))) + 1
                work = task_work / f'attempt-{attempt}'
                work.mkdir(parents=True, exist_ok=False)
                atomic_json(state_file, {"elapsed_seconds": elapsed + time.monotonic() - started,
                                         "inflight_started": time.time(), "task_id": row['id'], 'track': track})
                result = run_item(args, benchmark, row, track, profiles[benchmark], work)
                result.update(attempt=attempt, retried=attempt > 1)
                store.record(result)
                atomic_json(state_file, {"elapsed_seconds": elapsed + time.monotonic() - started})
                report(store)
                print(json.dumps({k: result[k] for k in ("benchmark", "track", "task_id", "status", "score", "failure_type")}), flush=True)
                if result["failure_type"] == "PROVIDER":
                    print("Provider circuit breaker stopped inference; repair before starting a new run.", flush=True)
                    return
                if 'memory resource gate' in result.get('error', ''):
                    print('Commit safety reserve reached; resume only after resource recovery.', flush=True)
                    return


if __name__ == "__main__":
    main()
