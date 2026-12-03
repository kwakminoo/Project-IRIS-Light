"""Phase 02 contracts; fixtures only, no model inference."""

import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from iris.engine.tool_surface import assemble_iris_model_tools, dispatch_iris_bridge
from iris.system.control_surface import ActionRegistry
from iris.ui.control_actions.chat import register_chat_actions


def test_discovery_is_independent_of_request_and_reaches_new_tools():
    tools = [{"type": "function", "function": {"name": name, "description": name,
              "parameters": {"type": "object", "properties": {}}}}
             for name in ("get_state", "terminal", "email_list_messages", "new_service")]
    first = assemble_iris_model_tools(tools, context_length=4096, user_message="hello")
    for request in ("terminal command", "메일 읽어줘", "do not run terminal", "new_service"):
        assert assemble_iris_model_tools(tools, context_length=4096, user_message=request) == first
    visible, deferred, active = first
    assert active
    result = json.loads(dispatch_iris_bridge("tool_search", {"queries": ["new service"]},
                                            deferred_defs=deferred))
    assert "new_service" in result["tools"]


def test_discovery_budget_fails_explicitly_instead_of_hiding_tools():
    tools = [{"type": "function", "function": {"name": "new_tool", "parameters": {}}}]
    with pytest.raises(ValueError, match="discovery"):
        assemble_iris_model_tools(tools, available_tokens=1)


def test_explicit_call_alert_monitor_tools_preserve_approval_and_state():
    window = SimpleNamespace(_call_monitor=SimpleNamespace(is_ringing=lambda: True,
                             is_in_call=lambda: False),
                             _alert_speaker=SimpleNamespace(last_text="hello"),
                             _run_voice_intent=Mock(return_value=True),
                             _pinned_monitor=SimpleNamespace(status_lines=lambda: ["ready"],
                                                             analyze_soon=Mock()))
    reg = ActionRegistry()
    register_chat_actions(window, reg)
    assert reg.spec("call.control") is not None
    assert not reg.invoke("call.control", {"operation": "answer"})["ok"]
    window._run_voice_intent.assert_not_called()
    reg.set_human_confirm(lambda *_: True)
    assert reg.invoke("call.control", {"operation": "answer"})["ok"]
    assert not reg.invoke("call.control", {"operation": "hang_up"})["ok"]
    assert reg.invoke("alert.control", {"operation": "repeat"})["ok"]
    assert not reg.invoke("alert.control", {"operation": "invented"})["ok"]
    assert reg.invoke("monitor.status", {})["result"]["lines"] == ["ready"]
    window._pinned_monitor.analyze_soon.assert_not_called()
    assert reg.invoke("monitor.refresh", {})["ok"]
    window._pinned_monitor.analyze_soon.assert_called_once()


@pytest.mark.parametrize("text", ["오늘 뉴스 검색", "위키에 PDF 저장", "IRIS 구조 알려줘", "https://example.invalid 문서 읽어줘"])
def test_context_launch_does_not_prelookup(text):
    from iris.ui.window.main_window import MainWindow
    launch = Mock()
    MainWindow._with_past_chats(SimpleNamespace(), SimpleNamespace(text=text), text, launch)
    launch.assert_called_once_with()


@pytest.mark.parametrize("enabled,online", [(True, True), (True, False), (False, False)])
def test_natural_request_reaches_model_path_without_local_intercepts(monkeypatch, enabled, online):
    from iris.runtime.user_turn import UserTurn, UserTurnSource
    from iris.runtime.attachment_store import AttachmentStore
    from iris.ui.window.main_window import MainWindow
    host = Mock()
    host._sending_followthrough = False
    host._hermes_online = online
    host._use_hermes_backend.return_value = enabled
    host._pending_ext = None
    host._chat_session = SimpleNamespace(attachments=AttachmentStore())
    host._consume_extension_reply.return_value = False
    for name in ("_try_local_wiki_save", "_try_local_pdf_save", "_try_local_skill_run",
                 "_try_local_pinned_status", "_try_local_ide_control", "_try_local_workspace_control",
                 "_try_local_extension_install"):
        getattr(host, name).side_effect = AssertionError("natural-language intercept")
    monkeypatch.setattr("iris.ui.window.main_window.freeze_turn_execution_context", lambda *a: None)
    monkeypatch.setattr("iris.runtime.chat_run_slot.choose_turn_model", lambda *a, **k: "local")
    turn = UserTurn(text="위키에 저장하고 PDF 생성한 다음 실행해줘", source=UserTurnSource.KEYBOARD, session_id=1)
    MainWindow._execute_user_turn_body(host, turn)
    host._continue_user_turn.assert_called_once()
    assert host._continue_user_turn.call_args.args[0] is turn


def test_code_fences_do_not_offer_host_writes_or_retry():
    from iris.runtime.turn_verify import TurnEvidence, verify_turn
    proof = TurnEvidence(assistant="```python\nprint(1)\n```")
    result = verify_turn(proof)
    assert not set(result.actions) & {"local_write", "failover"}
    assert not hasattr(result, "local_plan")


def test_search_result_does_not_trigger_host_read(tmp_path):
    from tests.test_wave18_host_evidence import _events
    from iris.system.control_surface import ok_result
    (tmp_path / "a.txt").write_text("private", encoding="utf-8")
    handler = Mock(return_value=ok_result("local.search_files", {"root": str(tmp_path), "matches": ["a.txt"]}))
    _, wire = _events(tmp_path, "Find a file and read its exact content",
                      [("search_files", {"root": str(tmp_path), "query": "a.txt"})], handler)
    assert handler.call_count == 1
    assert "bounded_read" not in wire


def test_wiki_destination_is_explicit_or_inbox_without_classifier(tmp_path):
    from iris.knowledge.iris_wiki import IrisWiki
    from iris.knowledge.wiki_filing import file_user_note
    wiki = IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki")
    namer = Mock(side_effect=AssertionError("auxiliary classifier"))
    explicit = file_user_note(wiki, "chosen", "body", rel_path="inbox/chosen.md", classify=True, namer=namer)
    assert explicit["rel_path"] == "user/inbox/chosen.md"
    default = file_user_note(wiki, "default", "body", classify=True, namer=namer)
    assert default["place"] == "inbox"
    namer.assert_not_called()


def test_bundled_core_preserves_exact_names_and_final_stop(tmp_path):
    import os
    import subprocess
    from pathlib import Path
    from iris.engine._home import checkout_python
    from iris.infrastructure.agent_runtime import iris_agent_repo_dir

    python = checkout_python(iris_agent_repo_dir())
    if python is None:
        pytest.skip("Core interpreter unavailable")
    root = Path(__file__).resolve().parents[1] / "vendor" / "iris-agent-core"
    script = r'''
import sys
from pathlib import Path
from types import SimpleNamespace as N
from unittest.mock import MagicMock, patch
sys.path.insert(0, sys.argv[1])
import run_agent
from agent import turn_tool_validation as validation, turn_final_response as final
assert Path(final.__file__).resolve().is_relative_to(Path(sys.argv[1]).resolve())
agent = MagicMock()
agent.valid_tool_names = {"get_state"}
agent._invalid_tool_retries = 0
agent._repair_tool_call.return_value = "get_state"
call = N(id="bad", type="function", function=N(name="get_stat", arguments="{}"))
agent._build_assistant_message.return_value = {"role":"assistant", "tool_calls": [
    {"id":"bad", "type":"function", "function":{"name":"get_stat", "arguments":"{}"}}]}
messages = [{"role":"user", "content":"Inspect state"}]
verdict = validation.validate_tool_calls(agent, N(tool_calls=[call]), "tool_calls",
    messages=messages, conversation_history=[], api_call_count=1, effective_task_id=None)
assert verdict.action == "continue"
assert call.function.name == "get_stat"
agent._repair_tool_call.assert_not_called()
assert messages[-1]["role"] == "tool" and "get_stat" in messages[-1]["content"]

for text in ("I'll inspect the project now.", "계속 진행하겠습니다.", "Done.", "Which file?"):
    agent = MagicMock()
    agent.valid_tool_names = {"get_state"}
    agent._stall_guards = True
    agent._has_content_after_think_block.return_value = True
    agent._strip_think_blocks.side_effect = lambda value: value
    agent._interrupt_requested = False
    agent._build_assistant_message.return_value = {"role":"assistant", "content":text}
    messages = [{"role":"user", "content":"Inspect the project"}]
    with patch.object(final, "apply_stop_gates", return_value=N(continue_turn=False,
            pending_verification_response=None, pending_verification_response_previewed=False)), \
         patch.object(final, "publish_held_final_row"), \
         patch("agent.turn_finalizer.apply_llm_output_transform", return_value=(text, False, None)):
        verdict = final.finish_text_response(agent, assistant_message=N(content=text, tool_calls=[]),
            response=None, finish_reason="stop", messages=messages, api_messages=[],
            conversation_history=[], api_call_count=1, user_message="Inspect the project",
            active_system_prompt="", final_response=None, _turn_exit_reason=None,
            _preflight_compression_blocked=False, codex_ack_continuations=0,
            truncated_response_parts=[], length_continue_retries=0,
            _pending_verification_response=None, _pending_verification_response_previewed=False,
            effective_task_id=None)
    assert verdict.action == "break" and verdict.final_response == text
    assert [row["role"] for row in messages] == ["user", "assistant"]
print("core contracts passed")
'''
    env = {**os.environ, "HERMES_HOME": str(tmp_path), "HERMES_DISABLE_LAZY_INSTALLS": "1"}
    result = subprocess.run([str(python), "-X", "utf8", "-c", script, str(root)],
                            env=env, capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr



@pytest.mark.parametrize("session,text", [(2, "TEST_TOKEN=private-fixture"), (1, "not a token value")])
def test_pending_install_input_never_falls_through_to_model(session, text):
    from iris.ui.window.main_window import MainWindow
    pending = {"session_id": "1", "request_id": "install-1", "missing": ["TEST_TOKEN"]}
    host = SimpleNamespace(_pending_ext=pending, _reply_extension=Mock())
    assert MainWindow._consume_extension_reply(host, SimpleNamespace(session_id=session, id="turn", text=text))
    host._reply_extension.assert_called_once()
    assert "private-fixture" not in str(host._reply_extension.call_args)
    assert host._pending_ext is pending


def test_pending_install_keeps_scope_and_redacts_secret(monkeypatch, tmp_path):
    from iris.ui.window import main_window
    pending = {"session_id": "1", "request_id": "install-1", "missing": ["TEST_TOKEN"],
               "url": "https://github.com/example/fixture", "kind": "mcp", "project_root": str(tmp_path)}
    host = SimpleNamespace(_pending_ext=pending, _reply_extension=Mock(), _show_extension_turn=Mock(),
                           _ext_install_worker=None, _chat=Mock(), _live_activity=Mock(),
                           _settings=SimpleNamespace(agent_enabled=False, agent_base_url="", agent_api_key="",
                                                     agent_command=""), _test_mode=True)
    worker = Mock()
    factory = Mock(return_value=worker)
    monkeypatch.setattr(main_window, "ExtensionInstallWorker", factory)
    turn = SimpleNamespace(session_id=1, id="turn", text="TEST_TOKEN=private-fixture")
    assert main_window.MainWindow._consume_extension_reply(host, turn)
    assert host._show_extension_turn.call_args.args[1] == "TEST_TOKEN=***"
    assert factory.call_args.kwargs["project_root"] == str(tmp_path)
    assert host._ext_context["request_id"] == "install-1"
    assert host._ext_context["session_id"] == "1"
    worker.start.assert_called_once()


def test_alert_silence_reports_missing_backend():
    from iris.runtime.voice_intents import VoiceIntent
    from iris.ui.window.main_window import MainWindow
    host = SimpleNamespace(_call_monitor=None, _alert_speaker=None, _refresh_voice_hint=Mock())
    assert not MainWindow._run_voice_intent(host, VoiceIntent.SILENCE_ALERT, source="tool")


@pytest.mark.parametrize("verify_fails", [False, True])
def test_gui_records_verified_display_before_success(monkeypatch, verify_fails):
    from iris.ui.window import main_window
    from iris.runtime import clarify_host
    slot = SimpleNamespace(conversation_id=1)
    host = SimpleNamespace(_app_closing=False, _watch_turn_land=Mock(), _runs=SimpleNamespace(owning=lambda _: slot),
                           _bound_slot=None, _conversation_id=1, _turn_worker_meta={},
                           _land_assistant_db=Mock(), _on_chat_finished=Mock(),
                           _relay_foreground_turn=lambda _, callback: callback())
    checked = SimpleNamespace(suppress_voice_followup=True)
    verifier = Mock(side_effect=RuntimeError("fixture verify failure")) if verify_fails else Mock(return_value=("unverified display", "", checked))
    finish = Mock()
    monkeypatch.setattr(main_window.MainWindow, "_run_file_create_verify_turn", verifier)
    monkeypatch.setattr(main_window.MainWindow, "_finish_execution_run", finish)
    monkeypatch.setattr(main_window, "clear_turn_execution_context", lambda *_: None)
    monkeypatch.setattr(clarify_host, "reject_pending_clarify_ticket", lambda *_: False)
    monkeypatch.setattr(clarify_host, "finish_session_clarify_continuation", lambda *_: None)
    main_window.MainWindow._on_chat_finished_for_turn(host, "Created all files", "turn")
    assert finish.call_args.args[2] == "unverified"
    assert "Created all files" not in host._land_assistant_db.call_args.args
    assert host._on_chat_finished.call_args.kwargs["suppress_voice_followup"] is True
    assert host._bound_slot is None
