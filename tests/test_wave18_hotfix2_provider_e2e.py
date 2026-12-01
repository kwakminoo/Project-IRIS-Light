"""Script responses only at the OpenAI provider boundary; keep the owned Engine and tool path."""

from __future__ import annotations

import json
import os
import sys
import threading
from contextlib import contextmanager, nullcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from iris.engine._home import checkout_python
from iris.engine.runtime import Engine
from iris.engine.types import CancelToken, ChatTranscript, EngineErrorCode, EngineHome, InternalSidecar, StatelessTurn, TurnFailed, TurnFinished
from iris.infrastructure.agent_runtime import iris_agent_repo_dir
from iris.infrastructure.agent_tool_registry import speak_invoke_agent_tool
from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
from iris.infrastructure.speak_capability import bind_live_control_surface
from iris.mcp.native_manager import NativeMCPManager
from iris.runtime.clarify_host import clear_clarify_pending, session_clarify_store
from iris.runtime.todo_host import drop_session_todo_store, session_todo_store
from iris.storage.database import Database
from iris.storage.execution_history import ExecutionHistory, ExecutionHistorySettings, save_execution_settings
from iris.knowledge.iris_wiki import IrisWiki
from iris.storage.local_access_prefs import SYSTEM, save_local_read_scope
from iris.system.control_surface import ActionRegistry, MainThreadInvoker
from iris.system.execution_context import ExecutionContext
from iris.system.execution_runtime import ProcessRegistry
from iris.ui.control_actions.local_files import register_local_file_actions
from iris.ui.control_actions.delegate import register_delegate_actions
from iris.ui.control_actions.clarify import register_clarify_actions
from iris.ui.control_actions.shell import register_shell_actions
from iris.ui.control_actions.todo import register_todo_actions
from iris.ui.control_actions.learning import register_learning_actions
from iris.ui.chat import skill_mcp_dialogs


@contextmanager
def _scripted_provider(respond, *, ollama_model=False, finish_for_request=None):
    requests: list[dict] = []

    class Provider(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            if not ollama_model or self.path != "/api/ps":
                self.send_error(404)
                return
            body = json.dumps({"models": [{"name": "gpt-oss:20b", "context_length": 8192}]}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:  # noqa: N802
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            if ollama_model and self.path == "/api/show":
                body = json.dumps({"model_info": {"gptoss.context_length": 131072},
                                   "capabilities": ["completion", "tools", "thinking"]}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path != "/v1/chat/completions":
                self.send_error(404)
                return
            request = json.loads(raw)
            requests.append(request)
            message = respond(request, len(requests))
            finish = (finish_for_request(request, len(requests)) if finish_for_request
                      else "tool_calls" if message.get("tool_calls") else "stop")
            if request.get("stream"):
                payloads = [
                    {"id": "scripted", "object": "chat.completion.chunk", "created": 1,
                     "model": "gpt-oss:20b", "choices": [{"index": 0, "delta": message, "finish_reason": None}]},
                    {"id": "scripted", "object": "chat.completion.chunk", "created": 1,
                     "model": "gpt-oss:20b", "choices": [{"index": 0, "delta": {}, "finish_reason": finish}]},
                ]
                body = b"".join(b"data: " + json.dumps(row).encode() + b"\n\n" for row in payloads) + b"data: [DONE]\n\n"
                content_type = "text/event-stream"
            else:
                body = json.dumps({"id": "scripted", "object": "chat.completion", "created": 1,
                                   "model": "gpt-oss:20b", "choices": [{"index": 0, "message": message,
                                                                        "finish_reason": finish}]}).encode()
                content_type = "application/json"
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args: object) -> None:
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server, requests
        finally:
            server.shutdown()
            thread.join(timeout=5)


def test_provider_call_ledger_records_length_before_recovery(tmp_path: Path) -> None:
    python = checkout_python(iris_agent_repo_dir())
    assert python is not None
    home = tmp_path / "engine"
    home.mkdir()
    (home / "config.yaml").write_text("agent:\n  tool_choice: auto\n", encoding="utf-8")
    with _scripted_provider(
        lambda _request, n: {"role": "assistant", "content": "partial" if n == 1 else "READY"},
        ollama_model=True,
        finish_for_request=lambda _request, n: "length" if n == 1 else "stop",
    ) as (server, requests):
        engine = Engine(InternalSidecar(home=EngineHome(home)), staged_python=python)
        calls = []
        engine.bind_execution_recorder(lambda kind, payload: calls.append(payload) if kind == "model_call" else None)
        turn = StatelessTurn(
            ChatTranscript.parse([{"role": "user", "content": "Reply READY."}]),
            IrisAgentInferenceTarget("gpt-oss:20b", "custom", f"http://127.0.0.1:{server.server_port}/v1", "test-token"),
            CancelToken(), reasoning_effort="high",
        )
        try:
            events = list(engine.run_turn(turn))
        finally:
            engine.shutdown()
    assert requests and calls, events
    assert calls[0]["finish_reason"] == "length" and calls[0]["token_limit_reached"] is True
    assert any(call["finish_reason"] == "stop" for call in calls[1:]), calls


@pytest.mark.parametrize("scenario", ("read", "high", "low", "invalid_effort", "fabricated", "invalid_arguments", "unauthorized", "recovery", "duplicate", "shell_approved", "shell_denied"))
def test_provider_boundary_native_read_has_real_host_evidence(tmp_path: Path, scenario: str) -> None:
    marker = "SCRIPTED_PROVIDER_FILE_9A4D"
    target = tmp_path / "fixture.txt"
    target.write_text(marker, encoding="utf-8")
    command = f"echo {marker}"
    invoked: list[str] = []

    def respond(_request: dict, request_number: int) -> dict:
            call = {
                "index": 0, "id": "call-scripted-read", "type": "function",
                "function": {"name": "local_read_file", "arguments": json.dumps({
                    "path": "relative.txt" if scenario == "invalid_arguments" or (scenario == "recovery" and request_number == 1) else str(target)
                })},
            }
            if scenario == "unauthorized":
                call["function"] = {"name": "terminal", "arguments": '{"command":"echo unauthorized"}'}
            elif scenario.startswith("shell_"):
                call["function"] = {"name": "terminal", "arguments": json.dumps({
                    "command": command, "cwd": str(tmp_path),
                })}
            tool_turn = (request_number == 1 and scenario != "fabricated") or (scenario == "recovery" and request_number == 2)
            tool_calls = [call, {**call, "index": 1}] if scenario == "duplicate" and request_number == 1 else [call]
            return ({"role": "assistant", "content": None, "tool_calls": tool_calls,
                     **({"reasoning_content": "private active reasoning"} if scenario == "high" else {})}
                    if tool_turn else {"role": "assistant", "content": marker,
                                       **({"reasoning_content": "private final reasoning"} if scenario == "high" else {})})

    python = checkout_python(iris_agent_repo_dir())
    assert python is not None, "Owned Agent Core interpreter required"
    db = Database(tmp_path / "isolated.db")
    save_local_read_scope(db, SYSTEM)
    registry = ActionRegistry()
    register_local_file_actions(SimpleNamespace(_db=db), registry)
    if scenario.startswith("shell_"):
        register_shell_actions(SimpleNamespace(_ui_mode="home", _chat=SimpleNamespace(),
                                               _conversation_id="scripted-session"), registry)
        registry.set_human_confirm(lambda _spec, _args: scenario == "shell_approved")
    process = ProcessRegistry(runs_root=tmp_path / "runs")
    bind_live_control_surface(SimpleNamespace(registry=registry, booting=False))
    try:
        with _scripted_provider(respond, ollama_model=True) as (server, requests):
            home = tmp_path / "engine"
            home.mkdir()
            (home / "config.yaml").write_text(
                "agent:\n  tool_choice: auto\n" + (f"  reasoning_effort: {scenario}\n" if scenario in {"high", "low"} else
                                                    "  reasoning_effort: max\n" if scenario == "invalid_effort" else ""),
                encoding="utf-8",
            )
            engine = Engine(InternalSidecar(home=EngineHome(home)), staged_python=python)
            recorder = None
            if scenario == "read":
                save_execution_settings(db, ExecutionHistorySettings(enabled=True))
                recorder = ExecutionHistory(db, IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki"))
                assert recorder.start("scripted-turn", conversation_id=1, session_id="scripted-session", request="read fixture", model="gpt-oss:20b", provider="scripted")
                engine.bind_execution_recorder(lambda kind, payload: recorder.event("scripted-turn", kind, payload))
            def invoke(action: str, args: dict) -> dict:
                invoked.append(action)
                return speak_invoke_agent_tool(action, args)

            engine.bind_tool_handler(invoke)
            goal = (f"Run this terminal command: `{command}` and give the actual output."
                    if scenario.startswith("shell_") else
                    f'Read "{target}" using Iris local file read and reply with its exact content.')
            turn = StatelessTurn(
                ChatTranscript.parse([{"role": "user", "content": goal}]),
                IrisAgentInferenceTarget("gpt-oss:20b", "custom", f"http://127.0.0.1:{server.server_port}/v1", "test-token"),
                CancelToken(), allowed_actions=frozenset({"shell.run" if scenario.startswith("shell_") else "local.read_file"}),
                execution_context=ExecutionContext(
                    session_id="scripted-session", conversation_id="scripted-session",
                    workspace_root=str(tmp_path), source="desktop", principal="iris.desktop",
                    inference_scope="local_ollama",
                ),
            )
            try:
                runtime_patch = (patch("iris.system.iris_shell.default_runtime", return_value=process)
                                 if scenario.startswith("shell_") else nullcontext())
                with runtime_patch:
                    events = list(engine.run_turn(turn))
                    if scenario == "high":
                        next_turn = StatelessTurn(
                            ChatTranscript.parse([{"role": "user", "content": goal},
                                                  {"role": "assistant", "content": marker},
                                                  {"role": "user", "content": "Repeat the result."}]),
                            turn.model, CancelToken(), allowed_actions=turn.allowed_actions,
                            execution_context=turn.execution_context,
                        )
                        next_events = list(engine.run_turn(next_turn))
            finally:
                engine.shutdown()
    finally:
        bind_live_control_surface(None)

    if scenario == "invalid_effort":
        assert isinstance(events[-1], TurnFailed), events
        assert "low, medium, or high" in events[-1].error.detail
        assert not requests
    elif scenario in ("read", "high", "low", "recovery", "duplicate", "shell_approved"):
        assert isinstance(events[-1], TurnFinished), events
        assert events[-1].text == marker
        if scenario == "read":
            assert recorder is not None
            assert [row["type"] for row in recorder.events("scripted-turn")].count("tool_call") == 1
            assert [row["type"] for row in recorder.events("scripted-turn")].count("tool_result") == 1
        assert len(requests) == (3 if scenario in {"recovery", "high"} else 2)
        assert any(row.get("role") == "tool" and marker in str(row.get("content"))
                   for row in requests[1 if scenario == "high" else -1].get("messages", []))
        if scenario in {"high", "low"}:
            assert requests[0].get("reasoning_effort") == scenario
        if scenario == "read":
            assert requests[0].get("reasoning_effort") == "medium"
        if scenario == "high":
            assert any(row.get("role") == "assistant" and row.get("reasoning_content")
                       for row in requests[1]["messages"])
            assert isinstance(next_events[-1], TurnFinished)
            assert all("reasoning" not in row and "reasoning_content" not in row
                       for row in requests[2]["messages"])
        if scenario == "shell_approved":
            assert invoked == ["shell.run"]
        else:
            assert invoked.count("local.read_file") == (2 if scenario == "recovery" else 1)
    else:
        assert isinstance(events[-1], TurnFailed), events
        assert events[-1].error.code is EngineErrorCode.COMPLETION_UNVERIFIED
        assert invoked.count("local.read_file") <= 1
        if scenario == "shell_denied":
            assert invoked == ["shell.run"]


@pytest.mark.parametrize("scenario", ("mcp", "mixed", "denied", "fabricated"))
def test_provider_boundary_mcp_uses_real_server_and_evidence(tmp_path: Path, scenario: str) -> None:
    marker = "SCRIPTED_MCP_RESULT_27C"
    file_value = "SCRIPTED_LOCAL_RESULT_9A4D"
    target = tmp_path / "fixture.txt"
    target.write_text(file_value, encoding="utf-8")
    script = tmp_path / "fixture_mcp.py"
    script.write_text('''import json
import sys
from pathlib import Path
for line in sys.stdin:
    request = json.loads(line)
    method = request.get("method")
    if "id" not in request:
        continue
    if method == "initialize":
        result = {"protocolVersion": request["params"]["protocolVersion"],
                  "capabilities": {"tools": {}}, "serverInfo": {"name": "fixture", "version": "1"}}
    elif method == "tools/list":
        result = {"tools": [{"name": "read", "inputSchema": {"type": "object", "properties": {}}}]}
    elif method == "tools/call":
        Path(__file__).with_suffix(".called").touch()
        result = {"content": [{"type": "text", "text": "SCRIPTED_MCP_RESULT_27C"}], "isError": False}
    else:
        result = {}
    print(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": result}), flush=True)
''', encoding="utf-8")
    home = tmp_path / "engine"
    home.mkdir()
    (home / "config.yaml").write_text("agent:\n  tool_choice: auto\n", encoding="utf-8")
    NativeMCPManager(home=home).register("fixture", {
        "command": sys.executable, "args": [str(script)], "enabled": True, "model_enabled": True,
    })
    python = checkout_python(iris_agent_repo_dir())
    assert python is not None
    db = Database(tmp_path / "isolated.db")
    save_local_read_scope(db, SYSTEM)
    registry = ActionRegistry()
    register_local_file_actions(SimpleNamespace(_db=db), registry)
    registry.set_human_confirm(lambda _spec, _args: scenario != "denied")
    bind_live_control_surface(SimpleNamespace(registry=registry, booting=False))

    def respond(request: dict, request_number: int) -> dict:
        names = [row["function"]["name"] for row in request.get("tools", [])]
        mcp_name = next(name for name in names if name.startswith("mcp_fixture_read_"))
        if scenario == "fabricated":
            return {"role": "assistant", "content": marker}
        if scenario == "mixed" and request_number == 1:
            name, args = "local_read_file", {"path": str(target)}
        elif request_number == (2 if scenario == "mixed" else 1):
            name, args = mcp_name, {}
        else:
            return {"role": "assistant", "content": f"{file_value}\n{marker}" if scenario == "mixed" else marker}
        return {"role": "assistant", "content": None, "tool_calls": [{
            "id": f"call-{request_number}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)},
        }]}

    try:
        with _scripted_provider(respond) as (server, requests):
            engine = Engine(InternalSidecar(home=EngineHome(home)), staged_python=python)
            engine.bind_tool_handler(speak_invoke_agent_tool)
            engine.bind_mcp_approval(lambda _spec, _args: scenario != "denied")
            goal = (f'Read "{target}" using Iris local file read, then ask the connected fixture service '
                    'for an exact reading. Reply with both exact values, file first.' if scenario == "mixed"
                    else "Ask the connected fixture service for an exact reading and reply with that exact reading.")
            turn = StatelessTurn(
                ChatTranscript.parse([{"role": "user", "content": goal}]),
                IrisAgentInferenceTarget("gpt-oss:20b", "custom", f"http://127.0.0.1:{server.server_port}/v1", "test-token"),
                CancelToken(),
                execution_context=ExecutionContext(
                    session_id="scripted-mcp", conversation_id="scripted-mcp", workspace_root=str(tmp_path),
                    source="desktop", principal="iris.desktop", inference_scope="local_ollama",
                ),
            )
            try:
                events = list(engine.run_turn(turn))
            finally:
                engine.shutdown()
    finally:
        bind_live_control_surface(None)

    assert requests
    called = script.with_suffix(".called").exists()
    if scenario in ("mcp", "mixed"):
        assert isinstance(events[-1], TurnFinished), events
        assert called
        assert marker in events[-1].text
        if scenario == "mixed":
            assert file_value in events[-1].text
    else:
        assert isinstance(events[-1], TurnFailed), events
        assert events[-1].error.code is EngineErrorCode.COMPLETION_UNVERIFIED
        assert not called


@pytest.mark.parametrize("scenario", ("todo", "delegate_aggregate", "delegate_invalid", "clarify_open"))
def test_provider_boundary_todo_and_delegate_contracts(tmp_path: Path, scenario: str) -> None:
    python = checkout_python(iris_agent_repo_dir())
    assert python is not None
    home = tmp_path / "engine"
    home.mkdir()
    (home / "config.yaml").write_text("agent:\n  tool_choice: auto\n", encoding="utf-8")
    session_id = f"scripted-{scenario}-{tmp_path.name}"
    action = "todo.manage" if scenario == "todo" else "clarify.manage" if scenario == "clarify_open" else "delegate.manage"
    model_tool = "todo_list" if scenario == "todo" else "clarify" if scenario == "clarify_open" else "delegate_task"
    arguments = ({"operation": "upsert", "id": "item-a", "content": "Check IRIS state",
                  "status": "in_progress", "expected_action": "get_state"} if scenario == "todo"
                 else {"operation": "open", "question_id": "question-a", "question_text": "Which file?"}
                 if scenario == "clarify_open" else
                 {"operation": "aggregate", **({"max_children": ""} if scenario == "delegate_invalid" else {})})
    invoked: list[str] = []
    registry = ActionRegistry()
    if scenario == "todo":
        register_todo_actions(registry)
    elif scenario == "clarify_open":
        register_clarify_actions(registry)
    else:
        register_delegate_actions(registry)
    invoker = MainThreadInvoker()
    invoker.bind(lambda fn, _timeout: fn())
    bind_live_control_surface(SimpleNamespace(registry=registry, invoker=invoker, booting=False))

    def respond(request: dict, number: int) -> dict:
        assert model_tool in [row["function"]["name"] for row in request.get("tools", [])]
        if number == 1:
            return {"role": "assistant", "content": None, "tool_calls": [{
                "id": "call-attribution", "type": "function",
                "function": {"name": model_tool, "arguments": json.dumps(arguments)},
            }]}
        return {"role": "assistant", "content": "Recorded host result."}

    try:
        with patch("pathlib.Path.home", return_value=tmp_path), _scripted_provider(respond) as (server, requests):
            engine = Engine(InternalSidecar(home=EngineHome(home)), staged_python=python)
            def invoke(name: str, args: dict) -> dict:
                invoked.append(name)
                return speak_invoke_agent_tool(name, args)

            engine.bind_tool_handler(invoke)
            turn = StatelessTurn(
                ChatTranscript.parse([{"role": "user", "content": f"Use Iris {model_tool} with {arguments}. Report the host result."}]),
                IrisAgentInferenceTarget("gpt-oss:20b", "custom", f"http://127.0.0.1:{server.server_port}/v1", "test-token"),
                CancelToken(), allowed_actions=frozenset({action}),
                execution_context=ExecutionContext(
                    session_id=session_id, conversation_id=session_id, workspace_root=str(tmp_path),
                    source="desktop", principal="iris.desktop", inference_scope="local_ollama",
                ),
            )
            try:
                events = list(engine.run_turn(turn))
            finally:
                engine.shutdown()
            assert isinstance(events[-1], TurnFinished), events
            tool_messages = [row for row in requests[-1].get("messages", []) if row.get("role") == "tool"]
            assert tool_messages, requests[-1]
            output = str(tool_messages[-1].get("content"))
            if scenario == "todo":
                assert invoked == ["todo.manage"]
                assert session_todo_store(session_id, persist=True).read_one("item-a").status == "in_progress"
            elif scenario == "clarify_open":
                assert invoked == ["clarify.manage"]
                assert session_clarify_store(session_id).state == "awaiting"
                assert "question-a" in output
            elif scenario == "delegate_aggregate":
                assert invoked == ["delegate.manage"]
                assert "children" in output
            else:
                assert "invalid_arguments" in output
    finally:
        if scenario == "todo":
            drop_session_todo_store(session_id)
        if scenario == "clarify_open":
            clear_clarify_pending(session_id)
        bind_live_control_surface(None)


@pytest.mark.parametrize("answer,finished", (("IRISSKILL42", True), ("FABRICATED42", False)))
def test_provider_boundary_skill_excerpt_uses_real_host_view(tmp_path: Path, monkeypatch, answer: str, finished: bool) -> None:
    marker = "IRISSKILL42"
    monkeypatch.setattr(skill_mcp_dialogs, "iris_agent_root", lambda: tmp_path / "agent")
    monkeypatch.setattr(skill_mcp_dialogs, "_sync_wiki_catalog", lambda: None)
    registry = ActionRegistry()
    register_learning_actions(SimpleNamespace(), registry)
    registry.set_human_confirm(lambda _spec, _args: True)
    created = registry.invoke("skill.manage", {"operation": "create", "name": "stage02-skill",
                                               "text": f"The exact validation result is {marker}."})
    assert created["ok"]
    invoker = MainThreadInvoker()
    invoker.bind(lambda fn, _timeout: fn())
    bind_live_control_surface(SimpleNamespace(registry=registry, invoker=invoker, booting=False))
    python = checkout_python(iris_agent_repo_dir())
    assert python is not None
    home = tmp_path / "engine"
    home.mkdir()
    (home / "config.yaml").write_text("agent:\n  tool_choice: auto\n", encoding="utf-8")

    def respond(request: dict, number: int) -> dict:
        assert "skill_view" in [row["function"]["name"] for row in request.get("tools", [])]
        if number == 1:
            return {"role": "assistant", "content": None, "tool_calls": [{
                "id": "call-skill", "type": "function",
                "function": {"name": "skill_view", "arguments": json.dumps({"name": "stage02-skill"})},
            }]}
        return {"role": "assistant", "content": answer}

    try:
        with _scripted_provider(respond) as (server, requests):
            engine = Engine(InternalSidecar(home=EngineHome(home)), staged_python=python)
            engine.bind_tool_handler(speak_invoke_agent_tool)
            turn = StatelessTurn(
                ChatTranscript.parse([{"role": "user", "content":
                                       "Use Iris skill_view to read stage02-skill. Report its exact validation result."}]),
                IrisAgentInferenceTarget("gpt-oss:20b", "custom", f"http://127.0.0.1:{server.server_port}/v1", "test-token"),
                CancelToken(), allowed_actions=frozenset({"skill.view"}),
                execution_context=ExecutionContext(session_id="stage02-skill", source="desktop"),
            )
            try:
                events = list(engine.run_turn(turn))
            finally:
                engine.shutdown()
    finally:
        bind_live_control_surface(None)

    tool_messages = [row for row in requests[-1].get("messages", []) if row.get("role") == "tool"]
    assert tool_messages and marker in str(tool_messages[-1].get("content"))
    if finished:
        assert events[-1] == TurnFinished(marker)
    else:
        assert isinstance(events[-1], TurnFailed)
        assert events[-1].error.code is EngineErrorCode.COMPLETION_UNVERIFIED
