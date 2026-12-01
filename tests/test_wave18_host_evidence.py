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
            mcp_binding=None, mcp_result=None):
    engine = Engine(InternalSidecar(home=EngineHome(tmp_path)))
    engine.bind_tool_handler(handler or Mock())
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


def test_explicit_shell_command_requires_host_execution(tmp_path):
    goal = "Run this terminal command: `echo finished` and give the actual output."
    events, wire = _events(tmp_path, goal)
    assert isinstance(events[-1], TurnFailed)
    assert events[-1].error.code is EngineErrorCode.COMPLETION_UNVERIFIED
    assert "완료 근거" in events[-1].error.user_message
    assert wire == ""

    wrong = Mock(return_value=ok_result("shell.run", {"command": "echo different", "exit_code": 0}))
    events, _ = _events(tmp_path, goal, [("terminal", {"command": "echo different"})], wrong)
    assert isinstance(events[-1], TurnFailed)

    good = Mock(return_value=ok_result("shell.run", {"command": "echo finished", "exit_code": 0, "stdout": "finished\n"}))
    events, _ = _events(tmp_path, goal, [("terminal", {"command": "echo finished"})], good)
    assert isinstance(events[-1], TurnFailed)
    events, _ = _events(tmp_path, goal, [("terminal", {"command": "echo finished"})], good, answer="finished")
    assert events[-1] == TurnFinished("finished")
    assert good.call_count == 2


def test_connected_service_exact_reply_requires_mcp_result(tmp_path):
    binding = MCPToolBinding("mcp_weather_read", "mcp:weather", "weather-service", "read",
                             {"type": "object", "properties": {}}, "config", "schema", "generation", "fingerprint")
    goal = "Ask the connected weather service for an exact reading and reply with that exact reading."
    result = {"ok": True, "status": "ok", "source": "weather-service",
              "data": {"content": [{"type": "text", "text": "27 C"}]}}
    assert isinstance(_events(tmp_path, goal)[0][-1], TurnFailed)
    calls = [(binding.model_name, {})]
    assert _events(tmp_path, goal, calls, answer="27 C", mcp_binding=binding,
                   mcp_result=result)[0][-1] == TurnFinished("27 C")
    assert isinstance(_events(tmp_path, goal, calls, answer="30 C", mcp_binding=binding,
                              mcp_result=result)[0][-1], TurnFailed)


def test_explicit_file_and_service_work_requires_both_results(tmp_path):
    file = tmp_path / "inventory.txt"
    file.write_text("FILE-VALUE", encoding="utf-8")
    binding = MCPToolBinding("mcp_weather_read", "mcp:weather", "weather-service", "read",
                             {"type": "object", "properties": {}}, "config", "schema", "generation", "fingerprint")
    goal = f'Read "{file}" using Iris local file read, then ask the connected weather service for a reading. Reply with both exact values, file content first.'
    read = ("local_read_file", {"path": str(file)})
    mcp = (binding.model_name, {})
    handler = Mock(return_value=ToolResult(
        True, "local.read_file", {"path": str(file), "content": "FILE-VALUE"}, status="success",
    ).as_dict())
    result = {"ok": True, "status": "ok", "source": "weather-service",
              "data": {"content": [{"type": "text", "text": "27 C"}]}}
    def run(calls, answer):
        return _events(tmp_path, goal, calls, handler, answer=answer, mcp_binding=binding,
                       mcp_result=result)[0][-1]
    assert isinstance(run([read], "FILE-VALUE\n27 C"), TurnFailed)
    assert run([mcp], "FILE-VALUE\n27 C") == TurnFinished("FILE-VALUE\n27 C")
    assert isinstance(run([mcp], "INVENTED\n27 C"), TurnFailed)
    assert run([read, mcp], "FILE-VALUE\n27 C") == TurnFinished("FILE-VALUE\n27 C")
    assert isinstance(run([read, mcp], "27 C\nFILE-VALUE"), TurnFailed)
    headless_goal = (f'First read the attached text file "{file}". Then obtain a fresh reading '
                     "from the connected weather service. Return the two unchanged values, file first.")
    assert isinstance(_events(tmp_path, headless_goal)[0][-1], TurnFailed)


def test_mixed_service_result_recovers_only_requested_file_read(tmp_path):
    file = tmp_path / "inventory.txt"
    file.write_text("FILE-VALUE", encoding="utf-8")
    binding = MCPToolBinding("mcp_weather_read", "mcp:weather", "weather-service", "read",
                             {"type": "object", "properties": {}}, "config", "schema", "generation", "fingerprint")
    goal = (f'Read "{file}" using Iris local file read, then ask the connected weather service '
            "for a reading. Reply with both exact values, file content first.")
    result = {"ok": True, "status": "ok", "source": "weather-service",
              "data": {"content": [{"type": "text", "text": "27 C"}]}}
    handler = Mock(return_value=ok_result("local.read_file", {"path": str(file), "content": "FILE-VALUE"}))
    events, wire = _events(tmp_path, goal, [(binding.model_name, {})], handler,
                           answer="FILE-VALUE\n27 C", mcp_binding=binding, mcp_result=result)
    assert events[-1] == TurnFinished("FILE-VALUE\n27 C")
    handler.assert_called_once()
    assert handler.call_args.args == ("local.read_file", {"path": str(file), "max_bytes": 4096})
    assert "FILE-VALUE" in wire


def test_mixed_truncated_read_is_recovered_before_exact_completion(tmp_path):
    file = tmp_path / "inventory.txt"
    file.write_text("FILE-VALUE", encoding="utf-8")
    binding = MCPToolBinding("mcp_weather_read", "mcp:weather", "weather-service", "read",
                             {"type": "object", "properties": {}}, "config", "schema", "generation", "fingerprint")
    goal = (f'Read "{file}" using Iris local file read, then ask the connected weather service '
            "for a reading. Reply with both exact values, file content first.")
    result = {"ok": True, "status": "ok", "source": "weather-service",
              "data": {"content": [{"type": "text", "text": "27 C"}]}}
    def handler(_action, args):
        short = args.get("max_bytes") == 7
        return ok_result("local.read_file", {"path": str(file),
                 "content": "FILE-VA" if short else "FILE-VALUE", "truncated": short})
    handler = Mock(side_effect=handler)
    calls = [("local_read_file", {"path": str(file), "max_bytes": 7}), (binding.model_name, {})]
    events, _ = _events(tmp_path, goal, calls, handler, answer="FILE-VALUE\n27 C",
                        mcp_binding=binding, mcp_result=result)
    assert events[-1] == TurnFinished("FILE-VALUE\n27 C")
    assert handler.call_count == 2
    assert handler.call_args_list[-1].args[1]["max_bytes"] == 4096


def test_product_tool_result_data_is_completion_evidence(tmp_path):
    goal = "Run this terminal command: `echo finished` and give the actual output."
    product_result = ToolResult(
        ok=True, action="shell.run", status="success",
        data={"command": "echo finished", "exit_code": 0, "stdout": "finished\n"},
    ).as_dict()
    events, _ = _events(
        tmp_path, goal, [("terminal", {"command": "echo finished"})],
        Mock(return_value=product_result), answer="finished",
    )
    assert events[-1] == TurnFinished("finished")


def test_unverified_completion_is_result_grounding_failure():
    assert diagnose_recovery(engine_code="completion_unverified") is RecoveryClass.RESULT_GROUNDING


def test_explicit_search_then_read_requires_both_related_host_results(tmp_path):
    root = tmp_path / "folder"
    file = root / "notes.txt"
    goal = f'Find a file under "{root}", search its filename first, then read its content.'
    search = ("search_files", {"root": str(root), "query": "notes", "mode": "name"})
    read = ("local_read_file", {"path": str(file)})
    result = {
        "local.search_files": ok_result("local.search_files", {"root": str(root), "matches": [file.name]}),
        "local.read_file": ok_result("local.read_file", {"path": str(file), "content": "some text"}),
    }
    handler = Mock(side_effect=lambda action, _args: result[action])
    assert isinstance(_events(tmp_path, goal, handler=handler)[0][-1], TurnFailed)
    assert isinstance(_events(tmp_path, goal, [search], handler)[0][-1], TurnFailed)
    assert isinstance(_events(tmp_path, goal, [read], handler)[0][-1], TurnFailed)
    assert isinstance(_events(tmp_path, goal, [read, search], handler)[0][-1], TurnFailed)
    assert _events(tmp_path, goal, [search, read], handler)[0][-1] == TurnFinished("The work is complete.")


def test_host_grounded_hyphen_variant_lands_as_exact_file_value(tmp_path):
    root = tmp_path / "folder"
    root.mkdir()
    file = root / "inventory.txt"
    file.write_text("IRIS-NATIVE-ABC", encoding="utf-8")
    goal = f'Find a file under "{root}", search its filename first, then read and return its exact content.'
    results = {
        "local.search_files": ok_result("local.search_files", {"root": str(root), "matches": [file.name]}),
        "local.read_file": ok_result("local.read_file", {"path": str(file), "content": "IRIS-NATIVE-ABC"}),
    }
    handler = Mock(side_effect=lambda action, _args: results[action])
    calls = [("search_files", {"root": str(root), "query": "inventory"}),
             ("local_read_file", {"path": str(file)})]
    events, _ = _events(tmp_path, goal, calls, handler, answer="IRIS‑NATIVE‑ABC")
    assert events[-1] == TurnFinished("IRIS-NATIVE-ABC")
    fake, _ = _events(tmp_path, goal, calls, handler, answer="IRIS‑NATIVE‑FAKE")
    assert isinstance(fake[-1], TurnFailed)


def test_one_matching_search_result_can_recover_one_safe_read(tmp_path):
    root = tmp_path / "folder"
    root.mkdir()
    file = root / "inventory.ffcdata"
    file.write_text("EXACT-CONTENT", encoding="utf-8")
    goal = f'Find the file in "{root}", search its filename first, then read and return its exact content.'
    search = ("search_files", {"root": str(root), "query": "inventory", "mode": "name"})
    results = {
        "local.search_files": ToolResult(True, "local.search_files", {"root": str(root), "matches": [file.name]}, status="success").as_dict(),
        "local.read_file": ToolResult(True, "local.read_file", {"path": str(file), "content": "EXACT-CONTENT"}, status="success").as_dict(),
    }
    handler = Mock(side_effect=lambda action, _args: results[action])
    events, wire = _events(tmp_path, goal, [search], handler, answer="EXACT-CONTENT")
    assert events[-1] == TurnFinished("EXACT-CONTENT")
    assert [call.args[0] for call in handler.call_args_list] == ["local.search_files", "local.read_file"]
    assert handler.call_args_list[1].args[1]["max_bytes"] == 4096
    assert "EXACT-CONTENT" in wire
    fake, _ = _events(tmp_path, goal, [search], handler, answer="FICTIONAL CONTENT")
    assert isinstance(fake[-1], TurnFailed)


def test_bounded_read_recovery_rejects_path_escape(tmp_path):
    root = tmp_path / "folder"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")
    goal = f'Find a file in "{root}", search its filename first, then read its content.'
    handler = Mock(return_value=ToolResult(
        True, "local.search_files", {"root": str(root), "matches": ["../outside.txt"]}, status="success",
    ).as_dict())
    events, _ = _events(tmp_path, goal,
                         [("search_files", {"root": str(root), "query": "outside", "mode": "name"})], handler)
    assert isinstance(events[-1], TurnFailed)
    assert handler.call_count == 1


def test_truncated_read_cannot_verify_exact_content(tmp_path):
    root = tmp_path / "folder"
    root.mkdir()
    file = root / "inventory.txt"
    file.write_text("actual longer content", encoding="utf-8")
    goal = f'Find a file in "{root}", search its filename first, then read and return its exact content.'
    results = {
        "local.search_files": ToolResult(True, "local.search_files", {"root": str(root), "matches": [file.name]}, status="success").as_dict(),
        "local.read_file": ToolResult(True, "local.read_file", {"path": str(file), "content": "actual", "truncated": True}, status="success").as_dict(),
    }
    handler = Mock(side_effect=lambda action, _args: results[action])
    events, _ = _events(tmp_path, goal,
                         [("search_files", {"root": str(root), "query": "inventory", "mode": "name"})],
                         handler, answer="actual")
    assert isinstance(events[-1], TurnFailed)


def test_bounded_read_recovery_failure_is_not_success(tmp_path):
    root = tmp_path / "folder"
    root.mkdir()
    (root / "inventory.txt").write_text("actual", encoding="utf-8")
    goal = f'Find a file in "{root}", search its filename first, then read its content.'
    def handler(action, _args):
        if action == "local.search_files":
            return ToolResult(True, action, {"root": str(root), "matches": ["inventory.txt"]}, status="success").as_dict()
        raise OSError("read failed")
    events, _ = _events(tmp_path, goal,
                         [("search_files", {"root": str(root), "query": "inventory", "mode": "name"})],
                         handler)
    assert isinstance(events[-1], TurnFailed)
    assert events[-1].error.code is EngineErrorCode.TOOL_TRANSPORT


def test_korean_explicit_work_is_guarded_but_howto_question_is_chat(tmp_path):
    shell_goal = "다음 셸 명령을 실행해줘: `echo ready` 출력도 알려줘."
    search_goal = f'폴더 "{tmp_path}"에서 파일을 찾아서 검색하고 읽어줘.'
    assert isinstance(_events(tmp_path, shell_goal)[0][-1], TurnFailed)
    assert isinstance(_events(tmp_path, search_goal)[0][-1], TurnFailed)
    assert _events(tmp_path, "파일을 검색하고 읽는 방법을 알려줘.")[0][-1] == TurnFinished("The work is complete.")


def test_failed_or_denied_tool_is_not_completion_evidence(tmp_path):
    goal = "Run this shell command: `echo ready` and return stdout."
    denied = Mock(return_value=err_result("shell.run", "approval denied", status="denied"))
    events, _ = _events(tmp_path, goal, [("terminal", {"command": "echo ready"})], denied)
    assert isinstance(events[-1], TurnFailed)


def test_normal_chat_does_not_require_tool_or_trigger_handler(tmp_path):
    handler = Mock()
    events, _ = _events(tmp_path, "How do I run a terminal command?", handler=handler)
    assert events[-1] == TurnFinished("The work is complete.")
    handler.assert_not_called()


def test_cancelled_turn_does_not_dispatch_or_report_success(tmp_path):
    handler = Mock()
    events, _ = _events(tmp_path, "Run this shell command: `echo ready`.",
                        [("terminal", {"command": "echo ready"})], handler, cancelled=True)
    assert events == [TurnCancelled()]
    handler.assert_not_called()


def test_explicit_skill_view_goal_requires_successful_host_evidence(tmp_path):
    goal = "Use Iris skill_view to read iris-check SKILL.md, then answer with the exact phrase READY-MARKER."
    result = ok_result("skill.view", {"name": "iris-check", "resource": "SKILL.md", "text": "READY-MARKER"})
    handler = Mock(return_value=result)

    assert isinstance(_events(tmp_path, goal)[0][-1], TurnFailed)

    missing_phrase = _events(
        tmp_path, goal, [("skill_view", {"name": "iris-check"})], handler, answer="I read it.",
    )[0][-1]
    assert isinstance(missing_phrase, TurnFailed)

    landed = _events(
        tmp_path, goal, [("skill_view", {"name": "iris-check"})], handler, answer="READY-MARKER",
    )[0][-1]
    assert landed == TurnFinished("READY-MARKER")


def test_skill_view_exact_answer_can_quote_result_from_longer_skill_text(tmp_path):
    goal = "Use Iris skill_view to read iris-check. Report its exact validation result."
    result = ok_result("skill.view", {"name": "iris-check", "resource": "SKILL.md",
                                       "text": "# Iris check\nThe exact validation result is IRISSKILL42.\n"})
    handler = Mock(return_value=result)

    events, _ = _events(tmp_path, goal, [("skill_view", {"name": "iris-check"})],
                        handler, answer="IRISSKILL42")
    assert events[-1] == TurnFinished("IRISSKILL42")
