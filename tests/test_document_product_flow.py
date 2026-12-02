"""Scripted provider and IDE boundary; real Engine, permissions, PDF, files and DB.

This verifies orchestration, not a model's understanding or a live Theia editor.
"""
import ast
import os
from contextlib import nullcontext
import json
import subprocess
import sys
from types import SimpleNamespace

import pytest

from tests.document_fixtures import FILES, project_pdf


def _exercise_document_flow(tmp_path, editor_opens, *, live=False):
    from tests.test_wave18_hotfix2_provider_e2e import _scripted_provider
    from iris.engine import Engine, EngineHome, InternalSidecar, TurnFinished
    from iris.engine._home import checkout_python
    from iris.engine.types import ChatTranscript, StatelessTurn, CancelToken
    from iris.infrastructure.agent_runtime import iris_agent_repo_dir
    from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget, resolve_iris_agent_inference
    from iris.infrastructure.agent_tool_registry import speak_invoke_agent_tool
    from iris.infrastructure.speak_capability import bind_live_control_surface
    from iris.runtime.chat_session import ChatSession
    from iris.storage.database import Database
    from iris.storage.execution_history import ExecutionHistory, ExecutionHistorySettings, save_execution_settings
    from iris.knowledge.iris_wiki import IrisWiki
    from iris.system.control_surface import ActionRegistry, MainThreadInvoker
    from iris.system.execution_context import ExecutionContext
    from iris.system.project_ops import write_project_file
    from iris.ui.control_actions.wiki import register_wiki_actions
    from iris.ui.control_actions.project import register_project_actions
    from iris.ui.workers.attachment_worker import AttachmentWorker

    db = Database(tmp_path / "history.db")
    session = ChatSession(db)
    cid = session.conversation_id
    folder = "사용자 지정 폴더"
    request = f"Implement all examples in {folder}; preserve independent files."
    worker = AttachmentWorker([str(project_pdf(tmp_path / "examples.pdf"))], store=session.attachments)
    prepared = []
    worker.prepared.connect(prepared.append)
    worker.run()
    assert len(prepared) == 1
    session.record("user", request, model_content=prepared[0].model_content(request))
    aid = prepared[0].attachments[0].attachment_id
    opened = []
    file_events = []
    class EditorBoundary:
        def create_file(self, path, content):
            return write_project_file(tmp_path, path, content)
        def open_file(self, path):
            opened.append(path)
            return {"opened": editor_opens, "viewer": "monaco", "error": "editor unavailable" if not editor_opens else ""}
    bound = SimpleNamespace(workspace_root=str(tmp_path), mode="workspace", ide_id="iris_ide")
    window = SimpleNamespace(_chat_session=session, _conversation_id=cid, _control_qt_invoker=None,
        _chat=SimpleNamespace(current_model=lambda: ""), _settings=SimpleNamespace(ollama_model=""),
        _get_bound_ide_session=lambda **k: bound, _iris_ide_bridge_client=lambda: EditorBoundary(),
        _wait_for_iris_ide_workspace=lambda root: "" if root == str(tmp_path) else "workspace mismatch",
        _note_tool_file_write=lambda *args: file_events.append(args),
        _live_activity=SimpleNamespace(append_instant_line=lambda _: None))
    registry = ActionRegistry()
    register_wiki_actions(window, registry)
    register_project_actions(window, registry)
    registry.set_human_confirm(lambda *_: True)
    invoker = MainThreadInvoker()
    invoker.bind(lambda fn, _timeout: fn())
    save_execution_settings(db, ExecutionHistorySettings(enabled=True))
    recorder = ExecutionHistory(db, IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki"))
    assert recorder.start("doc-flow", conversation_id=cid, session_id=str(cid), request=request, model="scripted", provider="scripted")
    steps = [("content_extract", {"attachment_id": aid, "page_from": 1, "page_to": 2}),
             ("content_extract", {"attachment_id": aid, "page_from": 3, "page_to": 4})]
    steps += [("write_file", {"path": f"{folder}/{name}", "content": body}) for name, body in FILES.items()]
    def respond(_request, number):
        if number <= len(steps):
            name, args = steps[number - 1]
            return {"role": "assistant", "content": None, "tool_calls": [{"id": f"doc-{number}", "type": "function",
                "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]}
        return {"role": "assistant", "content": "VERIFIED" if editor_opens else "PARTIAL: editor unavailable"}
    invoked = []
    python = checkout_python(iris_agent_repo_dir())
    assert python is not None, "BLOCKED: Owned Core interpreter required for scripted integration"
    bind_live_control_surface(SimpleNamespace(registry=registry, invoker=invoker, booting=False))
    try:
        with (nullcontext((None, [])) if live else _scripted_provider(respond, ollama_model=True)) as (server, requests):
            (tmp_path / "engine").mkdir()
            (tmp_path / "engine" / "config.yaml").write_text("agent:\n  tool_choice: auto\n", encoding="utf-8")
            engine = Engine(InternalSidecar(home=EngineHome(tmp_path / "engine")), staged_python=python)
            engine.bind_execution_recorder(lambda kind, event: recorder.event("doc-flow", kind, event))
            def invoke(action, args):
                result = speak_invoke_agent_tool(action, args)
                invoked.append((action, result))
                return result
            engine.bind_tool_handler(invoke)
            turn = StatelessTurn(ChatTranscript.parse([{"role": "user", "content": prepared[0].model_content(request)}]),
                (resolve_iris_agent_inference("gpt-oss:20b") if live else
                 IrisAgentInferenceTarget("gpt-oss:20b", "custom", f"http://127.0.0.1:{server.server_port}/v1", "test-token")),
                CancelToken(), allowed_actions=frozenset({"content.extract", "project.write_file"}),
                execution_context=ExecutionContext(conversation_id=str(cid), session_id=str(cid), workspace_root=str(tmp_path),
                                                   source="desktop", principal="iris.desktop", inference_scope="local_ollama"))
            try:
                events = list(engine.run_turn(turn))
            finally:
                engine.shutdown()
        assert isinstance(events[-1], TurnFinished), events[-1]
        if not live:
            assert len(invoked) == 5, [(a, r.get("error")) for a, r in invoked]
        assert any(a == "content.extract" and r["ok"] for a, r in invoked)
        assert [ok["ok"] for action, ok in invoked if action == "project.write_file"] == [editor_opens] * 3, [(a, r.get("error")) for a, r in invoked]
        for name, body in FILES.items():
            assert (tmp_path / folder / name).read_text(encoding="utf-8") == body
        assert len(opened) == 3
        assert len(file_events) == 3  # Disk writes occurred even when the editor could not open.
        assert all(result["data"]["on_disk"] and result["data"]["content_match"]
                   for action, result in invoked if action == "project.write_file")
        captured = recorder.events("doc-flow")
        assert sum(e["type"] == "tool_call" for e in captured) == len(invoked)
        assert sum(e["type"] == "tool_result" for e in captured) == len(invoked)
        session.record("assistant", events[-1].text)
        assert request == session.history[0]["content"]
        assert aid in session.history[0]["model_content"]
        ast.parse(FILES["main.py"])
        run = subprocess.run([sys.executable, "-B", "main.py"], cwd=tmp_path / folder, capture_output=True, text=True)
        assert run.returncode == 0 and run.stdout.strip() == "IRIS42"
        registry.set_human_confirm(lambda *_: False)
        denied = registry.invoke("project.write_file", {"path": f"{folder}/main.py", "content": "overwritten", "confirm": True})
        assert not denied["ok"]
        assert (tmp_path / folder / "main.py").read_text(encoding="utf-8") == FILES["main.py"]
    finally:
        bind_live_control_surface(None)
        recorder.close()
        db._conn.close()


@pytest.mark.parametrize("editor_opens", [True, False])
def test_document_tools_create_requested_project_and_record_evidence(tmp_path, editor_opens):
    _exercise_document_flow(tmp_path, editor_opens)


@pytest.mark.skipif(os.environ.get("IRIS_WAVE19_LIVE") != "1", reason="Phase04 opt-in: real local model project generation")
def test_live_document_project_files_and_execution(tmp_path):
    _exercise_document_flow(tmp_path, True, live=True)
