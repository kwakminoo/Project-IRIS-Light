"""Local provider boundary shared by raw and the existing IRIS native runtime."""
from __future__ import annotations

import copy
import contextlib
import json
import os
import queue
import socket
import subprocess
import threading
import time
import urllib.request
import urllib.error
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .core import Budget, BudgetExceeded, canonical, digest, stop_worker
from iris.context_budget import input_budget


@contextlib.contextmanager
def local_network_only():
    """Official helpers must not silently fall back to a cloud model or service."""
    original = socket.socket.connect
    def connect(connection, address):
        if isinstance(address, tuple) and address[0] not in {"127.0.0.1", "::1", "localhost"}:
            raise PermissionError("benchmark external network access denied")
        return original(connection, address)
    socket.socket.connect = connect
    try:
        yield
    finally:
        socket.socket.connect = original


def validate_task(task):
    url = urlsplit(task["base_url"])
    if (url.scheme != "http" or url.hostname not in {"127.0.0.1", "localhost"}
            or url.username or url.password or url.path not in {"", "/"} or url.query or url.fragment):
        raise ValueError("benchmark requires a loopback Ollama server")
    p = task["profile"]
    if (p["model"] != "gpt-oss:20b" or not p["model_digest"] or p["concurrency"] != 1
            or p["reasoning_effort"] != "high" or p["compression_policy"] != "off"
            or input_budget(p["allocated_context"], generation_tokens=p["max_generation_tokens"]) <= 0):
        raise ValueError("invalid fixed benchmark profile")
    if not isinstance(task["prompt"], str) or not task["prompt"].strip():
        raise ValueError("empty task prompt")
    names = []
    for tool in task["tools"]:
        function = tool["function"]
        if tool["type"] != "function" or function["parameters"].get("type") != "object":
            raise ValueError("invalid benchmark tool schema")
        names.append(function["name"])
    if len(names) != len(set(names)):
        raise ValueError("duplicate benchmark tool name")


def request_payload(profile, messages, tools, maximum):
    value = {"model": profile["model"], "messages": messages, "stream": False,
             "reasoning_effort": "high", "max_tokens": maximum,
             "temperature": profile["temperature"], "top_p": profile["top_p"]}
    if profile.get("seed") is not None:
        value["seed"] = profile["seed"]
    if tools:
        value["tools"] = tools
        value["tool_choice"] = "auto"
    return value


def clean_response(value):
    value = copy.deepcopy(value)
    for choice in value.get("choices", []):
        message = choice.get("message", {})
        for key in ("reasoning", "reasoning_content", "thinking"):
            message.pop(key, None)
    return value


def http_json(base, path, payload=None, timeout=30):
    data = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(base + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f'HTTP {exc.code}: {exc.read(4000).decode("utf-8", errors="replace")}') from exc


class LocalSession:
    def __init__(self, task, workspace):
        validate_task(task)
        self.task, self.profile, self.workspace = task, task["profile"], Path(workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)
        p = self.profile
        self.budget = Budget(max_calls=p["max_model_calls"], max_tools=p["max_tool_calls"],
                             max_generated=p["max_total_generation_tokens"], seconds=p["max_seconds"])
        self.calls, self.tool_calls = [], []
        self.error = None
        self.lock = threading.Lock()
        self.cancelled = False
        self.external_tools = False
        self.on_response = None
        self.on_request = None
        self.native_active = False
        self.internal_tool_calls = []
        self.artifact_scope = uuid.uuid4().hex

    def verify(self):
        models = http_json(self.task["base_url"], "/api/ps")["models"]
        if len(models) != 1:
            raise RuntimeError("Provider must have exactly one loaded model")
        row = models[0]
        if (row["name"] != self.profile["model"] or row["digest"] != self.profile["model_digest"]
                or row["context_length"] != self.profile["allocated_context"]):
            raise RuntimeError("Provider identity or context length changed")
        version = http_json(self.task["base_url"], "/api/version")["version"]
        if version != self.profile["ollama_version"]:
            raise RuntimeError("Provider version changed")

    def complete(self, messages, tools):
        with self.lock:
            if self.on_request is not None:
                self.on_request()
            if self.cancelled:
                raise RuntimeError("benchmark session closed")
            if self.profile.get('min_commit_free_bytes'):
                from .swe_adapter import resources
                if resources().get('commit_free', 0) < self.profile['min_commit_free_bytes']:
                    raise RuntimeError('memory resource gate: insufficient Windows Commit headroom')
            self.verify()
            maximum = self.budget.before_model(self.profile["max_generation_tokens"])
            # ponytail: use the same conservative preflight for both tracks; exact tokens come from Ollama.
            estimated = (len(canonical(messages)) + len(canonical(tools))) // 3 + 64
            if estimated > input_budget(self.profile["allocated_context"], generation_tokens=maximum):
                raise RuntimeError("context window exceeded before Provider call")
            payload = request_payload(self.profile, messages, tools, maximum)
            start = time.monotonic()
            row = {"call_index": self.budget.calls, "max_tokens": maximum,
                   "request_sha256": digest(payload), "input_tokens": None, "generated_tokens": None,
                   "finish_reason": "unknown", "provider_error": None}
            try:
                response = http_json(self.task["base_url"], "/v1/chat/completions", payload,
                                     timeout=self.budget.remaining_seconds())
                usage = response.get("usage", {})
                row.update(input_tokens=usage.get("prompt_tokens"), generated_tokens=usage.get("completion_tokens"),
                           cached_tokens=(usage.get('prompt_tokens_details') or {}).get('cached_tokens'),
                           finish_reason=response["choices"][0].get("finish_reason", "unknown"),
                           response_id=response.get("id"))
                self.budget.after_model(usage.get("completion_tokens"))
                actual_input = usage.get('prompt_tokens')
                if type(actual_input) is not int or actual_input < 0:
                    raise RuntimeError('unverified Provider input token usage')
                if actual_input > input_budget(self.profile['allocated_context'], generation_tokens=maximum):
                    raise RuntimeError('context window exceeded the verified input reservation')
                # Keep tool calls and final text, never store the private reasoning stream.
                row["response"] = clean_response(response)
                if self.native_active:
                    allowed = {t['function']['name'] for t in self.task['tools']}
                    if self.profile.get('result_artifacts'):
                        allowed.add('artifact_read')
                    for call in response['choices'][0]['message'].get('tool_calls') or []:
                        name = call['function']['name']
                        if name in {'tool_search', 'tool_describe'} or name not in allowed | {'tool_call'}:
                            self.budget.before_tool()
                            self.internal_tool_calls.append({**call, 'outcome':
                                'unverified' if name in {'tool_search', 'tool_describe'} else 'rejected_by_native_grant'})
                if self.on_response is not None:
                    self.on_response(response)
                return response
            except Exception as exc:
                row["provider_error"] = str(exc)
                self.error = str(exc)
                raise
            finally:
                row["elapsed_seconds"] = time.monotonic() - start
                self.calls.append(row)
                with (self.workspace / "model-calls.jsonl").open("a", encoding="utf-8") as ledger:
                    ledger.write(json.dumps(row, ensure_ascii=False) + "\n")
                    ledger.flush()
                    os.fsync(ledger.fileno())

    def invoke(self, name, args, handler):
        if self.external_tools:
            return handler(name, args)
        self.budget.before_tool()
        allowed = {t["function"]["name"] for t in self.task["tools"]}
        if name not in allowed:
            raise ValueError("tool error: tool is outside the task grant")
        record = {"name": name, "arguments": args, "ok": False}
        self.tool_calls.append(record)
        try:
            result = handler(name, args)
            record.update(ok=not (isinstance(result, dict) and result.get("ok") is False), result=result)
            return result
        except Exception as exc:
            record["error"] = str(exc)
            return {"ok": False, "error": str(exc)}

    def raw(self, handler=None):
        messages = [{"role": "user", "content": self.task["prompt"]}]
        while True:
            response = self.complete(messages, self.task["tools"])
            message = response["choices"][0]["message"]
            calls = message.get("tool_calls") or []
            if not calls or self.task.get("single_call"):
                return {"answer": message.get("content") or "", "tool_calls": calls}
            messages.append(message)
            for call in calls:
                result = self.invoke(call["function"]["name"], json.loads(call["function"]["arguments"]), handler)
                messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})

    def invoke_native(self, name, args, handler):
        if not self.profile.get('result_artifacts'):
            return self.invoke(name, args, handler)
        from iris.storage.result_artifacts import ResultArtifacts, project_result, ARTIFACT_SCHEMA
        from iris.infrastructure.speak_capability import validate_tool_arguments
        artifacts = ResultArtifacts(self.workspace / 'result-store')
        scope = dict(session=self.artifact_scope, workspace=str(self.workspace), principal='benchmark')
        if name == 'artifact_read':
            self.budget.before_tool()
            record = {'name': name, 'arguments': args, 'outcome': 'artifact_query'}
            self.internal_tool_calls.append(record)
            try:
                validate_tool_arguments(ARTIFACT_SCHEMA, args)
                result = {'ok': True, 'data': artifacts.query(**args, **scope,
                    allowed={t['function']['name'] for t in self.task['tools']})}
            except (ValueError, PermissionError, OSError) as exc:
                result = {'ok': False, 'error': str(exc)}
            record['result'] = result
            return result
        result = self.invoke(name, args, handler)
        if len(json.dumps(result, ensure_ascii=False)) <= 2000:
            return result
        from .core import tool_result_ok
        import sqlite3
        saved = result if isinstance(result, dict) else {'ok': tool_result_ok(result), 'data': result}
        try:
            reference = artifacts.save(saved, **scope, action=name, execution=self.artifact_scope,
                                       call=str(self.budget.tools))
            return project_result(saved, reference)
        except (OSError, ValueError, sqlite3.Error):
            # ponytail: mirror the host's lossless fallback; the context guard can refuse it.
            return result

    def iris(self, engine_python, handler=None):
        session = self
        self.native_active = True

        class Proxy(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                try:
                    if self.path not in {"/api/ps", "/api/tags", "/api/version"}:
                        raise ValueError("metadata endpoint denied")
                    self.reply(http_json(session.task["base_url"], self.path))
                except Exception as exc:
                    self.reply({"error": str(exc)}, 500)

            def do_POST(self):
                try:
                    body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                    if self.path == "/api/show":
                        self.reply(http_json(session.task["base_url"], self.path, {"model": session.profile["model"]}))
                    elif self.path == "/v1/chat/completions":
                        if body.get("model") != session.profile["model"]:
                            raise ValueError("model substitution denied")
                        response = session.complete(body["messages"], body.get("tools") or [])
                        if body.get("stream"):
                            self.stream_reply(response)
                        else:
                            self.reply(response)
                    else:
                        raise ValueError("endpoint denied")
                except Exception as exc:
                    session.error = str(exc)
                    self.reply({"error": {"message": str(exc), "type": "benchmark_boundary"}},
                               400 if isinstance(exc, BudgetExceeded) else 500)

            def reply(self, value, code=200):
                data = json.dumps(value).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def stream_reply(self, response):
                choice = response["choices"][0]
                delta = copy.deepcopy(choice["message"])
                for index, call in enumerate(delta.get("tool_calls") or []):
                    call["index"] = index
                base = {k: response[k] for k in ("id", "created", "model")}
                base["object"] = "chat.completion.chunk"
                chunks = [
                    {**base, "choices": [{"index": 0, "delta": delta, "finish_reason": None}]},
                    {**base, "choices": [{"index": 0, "delta": {}, "finish_reason": choice["finish_reason"]}]},
                    {**base, "choices": [], "usage": response.get("usage", {})},
                ]
                data = ("".join("data: " + json.dumps(c) + "\n\n" for c in chunks) + "data: [DONE]\n\n").encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Proxy)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        root = Path(__file__).resolve().parents[2]
        env = {k: v for k, v in os.environ.items()
               if k.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT"}}
        home = self.workspace / "home"
        home.mkdir(exist_ok=True)
        env.update(USERPROFILE=str(home), HOME=str(home), APPDATA=str(home), LOCALAPPDATA=str(home),
                   TEMP=str(home), TMP=str(home), HERMES_HOME=str(home), IRIS_AGENT_HOME=str(home),
                   PYTHON_DOTENV_DISABLED="1", HERMES_DISABLE_LAZY_INSTALLS="1")
        task = {**self.task, "base_url": f"http://127.0.0.1:{server.server_port}"}
        if self.profile.get('result_artifacts') and task['tools']:
            from iris.storage.result_artifacts import ARTIFACT_SCHEMA
            if any(t['function']['name'] == 'artifact_read' for t in task['tools']):
                raise ValueError('benchmark tool name collides with artifact_read')
            task = {**task, 'tools': [*task['tools'], {'type': 'function', 'function': {
                'name': 'artifact_read', 'description': 'Read or search a saved tool result without repeating its action.',
                'parameters': ARTIFACT_SCHEMA}}]}
        lines = queue.Queue()
        stderr = (self.workspace / "agent.stderr.log").open("w", encoding="utf-8")
        child = subprocess.Popen([str(engine_python), "-I", str(root / "iris/benchmark/agent_worker.py")],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr,
                                 text=True, encoding="utf-8", cwd=home, env=env,
                                 start_new_session=os.name != 'nt',
                                 creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)

        def read_lines():
            for line in child.stdout:
                lines.put(line)
            lines.put(None)

        threading.Thread(target=read_lines, daemon=True).start()
        try:
            child.stdin.write(json.dumps(task) + "\n")
            child.stdin.flush()
            while True:
                if self.cancelled:
                    raise RuntimeError("benchmark session closed")
                try:
                    line = lines.get(timeout=min(.2, self.budget.remaining_seconds()))
                except queue.Empty:
                    continue
                if line is None:
                    raise RuntimeError("IRIS worker exited without final result; inspect agent.stderr.log")
                event = json.loads(line)
                if event["t"] == "benchmark_tool":
                    result = self.invoke_native(event["name"], event["args"], handler)
                    child.stdin.write(json.dumps(result) + "\n")
                    child.stdin.flush()
                elif event["t"] == "done":
                    if self.error:
                        raise RuntimeError(self.error)
                    first_calls = (self.calls[0].get("response", {}).get("choices", [{}])[0]
                                   .get("message", {}).get("tool_calls", [])) if self.calls else []
                    return {"answer": event.get("text", ""), "tool_calls": first_calls}
                elif event["t"] == "fail":
                    raise RuntimeError(self.error or str(event))
        except queue.Empty:
            raise TimeoutError("IRIS task time budget exceeded") from None
        finally:
            stop_worker(child)
            child.wait(timeout=10)
            child.stdin.close()
            child.stdout.close()
            stderr.close()
            server.shutdown()
            server.server_close()
            self.native_active = False
