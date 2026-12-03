"""Host completion evidence for explicit tool work on the shared Engine path."""

import json
from contextlib import nullcontext
from io import StringIO
from queue import Queue
from types import SimpleNamespace
from unittest.mock import Mock, patch

from iris.engine.runtime import Engine
from iris.engine.types import CancelToken, EngineErrorCode, EngineHome, InternalSidecar, TurnCancelled, TurnFailed, TurnFinished
from iris.infrastructure.speak_capability import ToolResult, engine_tool_bindings
from iris.mcp.native_manager import MCPToolBinding, NativeMCPManager
from iris.system.agent_recovery import RecoveryClass, diagnose_recovery
from iris.system.control_surface import err_result, ok_result


def _events(tmp_path, goal, calls=(), handler=None, *, cancelled=False, answer="The work is complete.",
            mcp_binding=None, mcp_result=None, recorder=None):
    engine = Engine(InternalSidecar(home=EngineHome(tmp_path)))
    engine.bind_tool_handler(handler or Mock())
    if recorder is not None:
        engine.bind_execution_recorder(recorder)
    child = SimpleNamespace(stdin=StringIO())
    lines = Queue()
    bindings = {row.model_name: row for row in engine_tool_bindings("home")}
    if mcp_binding is not None:
        bindings[mcp_binding.model_name] = mcp_binding
    for index, (name, args) in enumerate(calls):
        binding = bindings[name]
        lines.put(json.dumps({
            "t": "tool_request", "id": f"request-{index}", "tool_call_id": f"call-{index}",
            "turn_id": "turn", "session_id": "session", "workspace_id": "",
            "name": name, "model_tool_name": name, "canonical_action": binding.canonical_action,
            "schema_fingerprint": binding.fingerprint, "args": args,
        }))
    lines.put(json.dumps({"t": "done", "turn_id": "turn", "text": answer}))
    token = CancelToken()
    if cancelled:
        token.cancel()
    mcp_patch = patch.object(NativeMCPManager, "invoke_binding", return_value=mcp_result) if mcp_binding else nullcontext()
    with patch.object(engine, "_stdout_lines", return_value=lines), mcp_patch:
        events = list(engine._read_turn_events(
            child, token, surface="home", turn_id="turn", session_id="session", goal=goal,
            mcp_bindings=(mcp_binding,) if mcp_binding else (),
        ))
    return events, child.stdin.getvalue()



def _state(actions, status="completed", remaining=None):
    return {"scope": "fixture request", "status": status, "remaining": remaining or [],
            "needs_user_input": False, "tasks": [
        {"id": str(i), "description": action, "status": "completed", "external": True,
         "action": action, "evidence": [{"execution_id": "turn", "request_id": f"request-{i}",
                                         "tool_call_id": f"call-{i}"}]}
        for i, action in enumerate(actions)]}


def _reported(tmp_path, calls, handler=None, *, state, **kwargs):
    return _events(tmp_path, "arbitrary request", [*calls, ("todo_list", {"operation": "report", "report": state})], handler, **kwargs)


def test_explicit_shell_command_requires_host_execution(tmp_path):
    state = _state(["shell.run"])
    good = Mock(return_value=ok_result("shell.run", {"command": "echo finished", "exit_code": 0}))
    for calls, verified in [([], False), ([("terminal", {"command": "echo finished"})], True)]:
        event = _reported(tmp_path, calls, good, state=state)[0][-1]
        assert event.host_validation["verified_completed"] is verified
    wrong = Mock(return_value=ok_result("shell.run", {"command": "echo different", "exit_code": 0}))
    assert not _reported(tmp_path, [("terminal", {"command": "echo finished"})], wrong, state=state)[0][-1].host_validation["verified_completed"]


def test_connected_service_requires_typed_result_and_source(tmp_path):
    binding = MCPToolBinding("mcp_weather_read", "mcp:weather", "weather-service", "read",
                             {"type": "object", "properties": {}}, "config", "schema", "generation", "fingerprint")
    result = {"ok": True, "status": "ok", "source": "weather-service",
              "data": {"content": [{"type": "text", "text": "27 C"}]}}
    for value, expected in [(result, True), ({**result, "source": "forged"}, False),
                            ({**result, "data": {"isError": True}}, False)]:
        events, _ = _reported(tmp_path, [(binding.model_name, {})], state=_state(["mcp:weather"]),
                             mcp_binding=binding, mcp_result=value)
        assert events[-1].host_validation["verified_completed"] is expected


def test_some_execution_does_not_complete_composite_request(tmp_path):
    state = _state(["local.search_files", "local.read_file"])
    handler = Mock(return_value=ok_result("local.search_files", {"matches": ["a.txt"]}))
    event, wire = _reported(tmp_path, [("search_files", {"root": str(tmp_path), "query": "a"})], handler, state=state)
    assert not event[-1].host_validation["verified_completed"]
    assert handler.call_count == 1
    assert "bounded_read" not in wire


def test_search_result_never_causes_implicit_read_even_for_path_escape(tmp_path):
    handler = Mock(return_value=ok_result("local.search_files", {"root": str(tmp_path), "matches": ["../outside.txt"]}))
    events, wire = _events(tmp_path, "Find and read every file", [("search_files", {"root": str(tmp_path), "query": "outside"})], handler)
    assert handler.call_count == 1
    assert not events[-1].host_validation["verified_completed"]
    assert "bounded_read" not in wire


def test_model_text_is_preserved_and_not_used_as_execution_evidence(tmp_path):
    handler = Mock(return_value=ok_result("local.read_file", {"content": "IRIS-NATIVE-ABC", "truncated": True}))
    for text in ("IRIS‑NATIVE‑ABC", "FICTIONAL CONTENT", "완료했습니다. 계속할까요?"):
        event = _events(tmp_path, "Read the exact file content", [("local_read_file", {"path": "fixture"})], handler, answer=text)[0][-1]
        assert event.text == text
        assert event.host_validation["verification_status"] == "unreported"
        assert event.completion_status == "unverified"


def test_failed_denied_and_running_tools_return_structured_errors(tmp_path):
    for result in (err_result("shell.run", "approval denied", status="denied"),
                   ok_result("shell.run", {"command": "echo ready", "exit_code": None}),
                   ok_result("shell.run", {"command": "echo ready", "exit_code": 1})):
        events, wire = _reported(tmp_path, [("terminal", {"command": "echo ready"})],
            Mock(return_value=result), state=_state(["shell.run"]))
        assert events[-1].host_validation["errors"]
        assert not events[-1].host_validation["verified_completed"]
        assert "host_evidence" in wire


def test_normal_chat_and_completion_prose_do_not_dispatch(tmp_path):
    handler = Mock()
    for goal in ("How do I run a command?", "파일을 작성해줘", "오늘 어때"):
        for answer in ("완료했습니다", "작성했습니다", "계속할까요", "이어서 진행하겠습니다"):
            events, wire = _events(tmp_path, goal, handler=handler, answer=answer)
            assert events[-1].text == answer
            assert not events[-1].host_validation["verified_completed"]
            assert wire == ""
    handler.assert_not_called()


def test_cancelled_turn_does_not_dispatch_or_report_success(tmp_path):
    handler = Mock()
    events, _ = _events(tmp_path, "Run command", [("terminal", {"command": "echo ready"})], handler, cancelled=True)
    assert events == [TurnCancelled()]
    handler.assert_not_called()


def test_unverified_completion_is_result_grounding_failure():
    assert diagnose_recovery(engine_code="completion_unverified") is RecoveryClass.RESULT_GROUNDING
