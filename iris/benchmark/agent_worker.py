"""Fresh managed worker; reuse IRIS's installed Core and native execution path."""
import json
import sys
import uuid
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main():
    task = json.loads(sys.stdin.readline())
    from iris.benchmark.providers import validate_task, local_network_only
    validate_task(task)
    from agent.safe_worker_policy import _bind_safe_worker_policy
    _bind_safe_worker_policy(safe_mode=True, ignore_user_config=True, config={
        "model": {"ollama_num_ctx": max(64000, task["profile"]["allocated_context"])},
        "agent": {"max_turns": task["profile"]["max_model_calls"], "tool_choice": "auto"},
        "compression": {"enabled": False},
    })
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_iris_benchmark_sidecar", Path(__file__).resolve().parents[1] / "engine/_sidecar_main.py")
    sidecar = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = sidecar
    spec.loader.exec_module(sidecar)
    sys.stdout = sys.stderr
    from iris.benchmark.core import digest

    def emit(event):
        if event.get("t") in {"done", "fail", "benchmark_tool"}:
            sidecar._HOST_STDOUT.write(json.dumps(event) + "\n")
            sidecar._HOST_STDOUT.flush()

    tool_lock = threading.Lock()
    def request_tool(action, args, **kwargs):
        with tool_lock:
            name = action.removeprefix("benchmark:")
            emit({"t": "benchmark_tool", "name": name, "args": args})
            return sys.stdin.readline().strip()

    sidecar._emit = emit
    sidecar._request_native_tool = request_tool
    bindings = [{"model_name": t["function"]["name"],
                 "canonical_action": "benchmark:" + t["function"]["name"],
                 "description": t["function"].get("description", ""),
                 "input_schema": t["function"]["parameters"], "fingerprint": digest(t),
                 "source": "mcp", "source_name": "benchmark"} for t in task["tools"]]
    session = "benchmark-" + uuid.uuid4().hex
    raw = {"model": task["profile"]["model"], "provider": "ollama", "ollama": True,
           "base_url": task["base_url"] + "/v1", "api_key": "ollama", "benchmark": True,
           "benchmark_profile": task["profile"], "auto_compact": False, "speak_surface": "home",
           "allowed_actions": [b["canonical_action"] for b in bindings], "mcp_bindings": bindings,
           "messages": task.get("history", []) + [{"role": "user", "content": task["prompt"]}], "reasoning_effort": "high",
           "turn_id": session, "session_id": session, "workspace_id": session}
    try:
        with local_network_only():
            sidecar._run_agent_turn(sidecar._agent_class(), task.get("history", []), task["prompt"], raw)
    except Exception as exc:
        emit({"t": "fail", "error": str(exc)})


if __name__ == "__main__":
    main()
