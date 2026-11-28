"""Real host-result Todo evidence, persistence, and cancellation contracts."""

import json
from io import StringIO
from queue import Queue
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from iris.engine.runtime import Engine
from iris.engine.types import CancelToken, EngineHome, InternalSidecar, TurnCancelled
from iris.infrastructure.speak_capability import engine_tool_bindings
from iris.runtime.todo_host import drop_session_todo_store, evidence_for_host_tool_result, session_todo_store
from iris.system.control_surface import ok_result
from iris.system.execution_context import make_execution_context


def _tool_result(tmp_path, session, result, *, canonical_action=None, trusted_context=True,
                 context_turn_id="turn-1"):
    engine = Engine(InternalSidecar(home=EngineHome(tmp_path)))
    engine.bind_tool_handler(lambda _action, _args: result)
    binding = {row.model_name: row for row in engine_tool_bindings("home")}["get_state"]
    child = SimpleNamespace(stdin=StringIO())
    lines = Queue()
    lines.put(json.dumps({
        "t": "tool_request", "id": "request-1", "tool_call_id": "call-1",
        "turn_id": "turn-1", "session_id": session, "workspace_id": "",
        "name": binding.model_name, "model_tool_name": binding.model_name,
        "canonical_action": canonical_action or binding.canonical_action,
        "schema_fingerprint": binding.fingerprint, "args": {},
    }))
    lines.put(json.dumps({"t": "done", "turn_id": "turn-1", "text": "done"}))
    context = (make_execution_context(session_id=session, turn_id=context_turn_id, source="desktop",
                                      principal="iris.desktop") if trusted_context else None)
    with patch.object(engine, "_stdout_lines", return_value=lines):
        list(engine._read_turn_events(child, CancelToken(), surface="home", turn_id="turn-1",
                                      session_id=session, execution_context=context))
    return json.loads(child.stdin.getvalue())["result"]


def test_bound_success_mints_scoped_single_use_proof(tmp_path):
    sid = "todo-real-result"
    drop_session_todo_store(sid)
    store = session_todo_store(sid, persist_dir=tmp_path)
    store.upsert("a", "Inspect current state", status="in_progress", expected_action="get_state")
    store.upsert("b", "Next work", depends_on=["a"])
    result = _tool_result(tmp_path, sid, ok_result("get_state", {"ready": True}))
    proof = result["todo_evidence"]
    assert proof["item_id"] == "a"
    with pytest.raises(ValueError):
        store.complete("b", evidence=store.ledger.resolve_token(proof["token"], session_id=sid, item_id="b"))
    store.complete("a", evidence=store.ledger.resolve_token(proof["token"], session_id=sid, item_id="a"))
    assert store.read_one("b").status == "pending"
    with pytest.raises(ValueError):
        store.ledger.resolve_token(proof["token"], session_id=sid, item_id="a")
    drop_session_todo_store(sid)
    reloaded = session_todo_store(sid, persist_dir=tmp_path)
    assert reloaded.read_one("a").status == "completed"
    assert reloaded.read_one("b").status == "pending"
    drop_session_todo_store(sid)


def test_gui_context_turn_id_can_differ_from_engine_protocol_turn_id(tmp_path):
    sid = "todo-ui-turn"
    drop_session_todo_store(sid)
    store = session_todo_store(sid, persist_dir=tmp_path)
    store.upsert("a", "Inspect state", status="in_progress", expected_action="get_state")
    result = _tool_result(tmp_path, sid, ok_result("get_state", {"ready": True}),
                          context_turn_id="ui-turn-42")
    assert result["todo_evidence"]["item_id"] == "a"
    proof = store.ledger.resolve_token(result["todo_evidence"]["token"], session_id=sid, item_id="a")
    assert "call=call-1" in proof.detail
    drop_session_todo_store(sid)


def test_failed_or_ambiguous_result_cannot_mint(tmp_path):
    sid = "todo-no-proof"
    drop_session_todo_store(sid)
    store = session_todo_store(sid, persist_dir=tmp_path)
    store.upsert("a", "First", status="in_progress", expected_action="get_state")
    failed = _tool_result(tmp_path, sid, {"ok": False, "action": "get_state", "status": "failed", "error": "denied"})
    assert "todo_evidence" not in failed
    store.upsert("b", "Second", status="in_progress", expected_action="get_state")
    ambiguous = _tool_result(tmp_path, sid, ok_result("get_state", {"ready": True}))
    assert "todo_evidence" not in ambiguous
    drop_session_todo_store(sid)


def test_unrelated_tool_result_is_not_a_todo_completion(tmp_path):
    sid = "todo-wrong-action"
    drop_session_todo_store(sid)
    store = session_todo_store(sid, persist_dir=tmp_path)
    store.upsert("a", "Read the file", status="in_progress", expected_action="local.read_file")
    result = _tool_result(tmp_path, sid, ok_result("get_state", {"ready": True}))
    assert "todo_evidence" not in result
    assert store.read_one("a").status == "in_progress"
    drop_session_todo_store(sid)


def test_unbound_or_self_certifying_result_cannot_mint(tmp_path):
    sid = "todo-untrusted"
    drop_session_todo_store(sid)
    store = session_todo_store(sid, persist_dir=tmp_path)
    store.upsert("a", "Inspect current state", status="in_progress", expected_action="get_state")
    forged_binding = _tool_result(tmp_path, sid, ok_result("get_state", {"ready": True}),
                                  canonical_action="todo.manage")
    assert "todo_evidence" not in forged_binding
    missing_context = _tool_result(tmp_path, sid, ok_result("get_state", {"ready": True}),
                                   trusted_context=False)
    assert "todo_evidence" not in missing_context
    store.upsert("a", "Inspect current state", status="in_progress", expected_action="todo.manage")
    assert evidence_for_host_tool_result(sid, turn_id="turn-1", call_id="call-2", action="todo.manage") is None
    result = _tool_result(tmp_path, sid, ok_result("get_state", {"ready": True}))
    assert "todo_evidence" not in result
    drop_session_todo_store(sid)


def test_proof_rejects_foreign_session_changed_action_and_reuse(tmp_path):
    sid = "todo-scope"
    drop_session_todo_store(sid)
    store = session_todo_store(sid, persist_dir=tmp_path)
    store.upsert("a", "Read file", status="in_progress", expected_action="get_state")
    proof = _tool_result(tmp_path, sid, ok_result("get_state", {"ready": True}))["todo_evidence"]
    with pytest.raises(ValueError, match="session"):
        store.ledger.resolve_token(proof["token"], session_id="other", item_id="a")
    store.upsert("a", "Read file", status="in_progress", expected_action="local.read_file")
    with pytest.raises(ValueError, match="action"):
        store.complete("a", evidence=store.ledger.resolve_token(proof["token"], session_id=sid, item_id="a"))
    store.upsert("a", "Read file", status="in_progress", expected_action="get_state")
    store.complete("a", evidence=store.ledger.resolve_token(proof["token"], session_id=sid, item_id="a"))
    with pytest.raises(ValueError, match="consumed"):
        store.ledger.resolve_token(proof["token"], session_id=sid, item_id="a")
    with pytest.raises(ValueError, match="completed"):
        store.upsert("a", "Reset it", status="pending")
    drop_session_todo_store(sid)


def test_cancelled_turn_clears_active_todos_but_keeps_partial_completion(tmp_path):
    sid = "todo-cancel"
    drop_session_todo_store(sid)
    store = session_todo_store(sid, persist_dir=tmp_path)
    store.upsert("done", "Already done", status="in_progress", expected_action="get_state")
    proof = _tool_result(tmp_path, sid, ok_result("get_state", {"ready": True}))["todo_evidence"]
    store.complete("done", evidence=store.ledger.resolve_token(proof["token"], session_id=sid, item_id="done"))
    store.upsert("pending", "Later")
    engine = Engine(InternalSidecar(home=EngineHome(tmp_path)))
    token = CancelToken()
    token.cancel()
    child = SimpleNamespace(stdin=StringIO())
    with patch.object(engine, "_stdout_lines", return_value=Queue()):
        events = list(engine._read_turn_events(child, token, surface="home", turn_id="turn-2", session_id=sid))
    assert events == [TurnCancelled()]
    assert store.read_one("done").status == "completed"
    assert store.read_one("pending").status == "cancelled"
    drop_session_todo_store(sid)
    restored = session_todo_store(sid, persist_dir=tmp_path)
    assert restored.read_one("pending").status == "cancelled"
    drop_session_todo_store(sid)


def test_opaque_product_session_uses_default_persistence(tmp_path, monkeypatch):
    import iris.runtime.todo_host as todo_host

    monkeypatch.setattr(todo_host.Path, "home", lambda: tmp_path)
    sid = "opaque-product-session"
    drop_session_todo_store(sid)
    first = session_todo_store(sid, persist=True)
    first.upsert("a", "Save progress", status="pending")
    drop_session_todo_store(sid)
    assert session_todo_store(sid, persist=True).read_one("a").content == "Save progress"
    drop_session_todo_store(sid)
