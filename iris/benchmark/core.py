from __future__ import annotations

import hashlib
import json
import os
import random
import time
import subprocess
import signal
from pathlib import Path


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def tool_result_ok(value):
    if isinstance(value, str):
        if value.lstrip().lower().startswith(('error', 'traceback')):
            return False
        try:
            value = json.loads(value)
        except (ValueError, TypeError):
            return True
    return not (isinstance(value, dict) and
                (value.get('error') or value.get('ok') is False or value.get('success') is False))


def stop_worker(child):
    if child.poll() is not None:
        return
    if os.name == 'nt':
        result = subprocess.run(['taskkill', '/PID', str(child.pid), '/T', '/F'],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        if result.returncode and child.poll() is None:
            raise RuntimeError('Provider worker cleanup failed; stop inference')
    else:
        os.killpg(child.pid, signal.SIGKILL)
    child.wait(timeout=10)


def bounded_process(command, *, input, timeout, **kwargs):
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, encoding='utf-8', start_new_session=os.name != 'nt',
                          creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0, **kwargs) as child:
        try:
            stdout, stderr = child.communicate(input, timeout=timeout)
        except BaseException:
            stop_worker(child)
            raise
        return subprocess.CompletedProcess(command, child.returncode, stdout, stderr)


def atomic_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


class RunStore:
    """Per-item atomic commits are authoritative; JSONL/CSV are derived reports."""

    def __init__(self, root, manifest, *, resume=False):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = (self.root / "run.lock").open("a+b")
        self.lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self.lock.close()
            raise RuntimeError("run is locked by another process") from exc
        try:
            path = self.root / "manifest.json"
            if path.exists():
                existing = json.loads(path.read_text(encoding="utf-8"))
                if existing != manifest:
                    raise ValueError("run manifest changed; use a new run ID")
                if not resume:
                    raise ValueError("run exists; use --resume")
            else:
                if resume:
                    raise ValueError("resume manifest does not exist")
                atomic_json(path, manifest)
            (self.root / "items").mkdir(exist_ok=True)
        except BaseException:
            self.close()
            raise

    def path(self, benchmark, track, task_id):
        return self.root / "items" / (digest([benchmark, track, task_id]) + ".json")

    def completed(self, benchmark, track, task_id):
        return self.path(benchmark, track, task_id).exists()

    def record(self, row):
        path = self.path(row["benchmark"], row["track"], row["task_id"])
        if path.exists():
            raise ValueError("item already completed")
        atomic_json(path, row)

    def results(self):
        return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((self.root / "items").glob("*.json"))]

    def close(self):
        if not self.lock.closed:
            self.lock.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.lock, fcntl.LOCK_UN)
            self.lock.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class BudgetExceeded(RuntimeError):
    pass


class Budget:
    def __init__(self, *, max_calls, max_tools, max_generated, seconds):
        if any(type(n) is not int or n < 1 for n in (max_calls, max_generated, seconds)) or max_tools < 0:
            raise ValueError("invalid execution budget")
        self.max_calls, self.max_tools, self.max_generated = max_calls, max_tools, max_generated
        self.deadline = time.monotonic() + seconds
        self.calls = self.tools = self.generated = 0

    def remaining_seconds(self):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("task time budget exceeded")
        return remaining

    def before_model(self, per_call):
        self.remaining_seconds()
        if self.calls >= self.max_calls or self.generated >= self.max_generated:
            raise BudgetExceeded("model call or generation budget exceeded")
        self.calls += 1
        return min(per_call, self.max_generated - self.generated)

    def after_model(self, generated):
        if type(generated) is not int or generated < 0:
            self.generated = self.max_generated
            raise BudgetExceeded("Provider generated token usage is unknown")
        self.generated += generated
        if self.generated > self.max_generated:
            raise BudgetExceeded("Provider exceeded total generation budget")

    def before_tool(self):
        self.remaining_seconds()
        if self.tools >= self.max_tools:
            raise BudgetExceeded("tool budget exceeded")
        self.tools += 1


def select_tasks(tasks, count, *, seed=123):
    groups = {}
    for task in sorted(tasks, key=lambda t: str(t["id"])):
        groups.setdefault(task["category"], []).append(task)
    if len({str(t["id"]) for t in tasks}) != len(tasks):
        raise ValueError("duplicate task ID")
    rng = random.Random(seed)
    for group in groups.values():
        rng.shuffle(group)
    chosen = []
    while groups and len(chosen) < count:
        for category in sorted(list(groups)):
            chosen.append(groups[category].pop())
            if not groups[category]:
                del groups[category]
            if len(chosen) == count:
                break
    return chosen


def classify_failure(message):
    text = str(message).lower()
    for kind, terms in (
        ('MODEL', ('model output empty',)),
        ("CONTEXT", ("context window", "context_overflow", "context length")),
        ("TIMEOUT", ("timed out", "timeout", "time budget")),
        ("BUDGET_EXCEEDED", ("budget exceeded", "budget exhausted")),
        ("PROVIDER", ("http 500", "http error", "cuda", "connection", "provider")),
        ("EVALUATOR", ("evaluator", "scorer")),
        ("ENVIRONMENT", ("docker", "disk", "memory", "dependency")),
        ("TOOL", ("tool error",)),
        ("UNVERIFIED", ("unverified",)),
    ):
        if any(term in text for term in terms):
            return kind
    return "SYSTEM"
