"""Phase 02: active context is separate from immutable chat history."""

from pathlib import Path
import json

import pytest

from iris.runtime.chat_session import ChatSession
from iris.runtime.chat_context import active_messages, compact, reset
from iris.context_budget import input_budget
from iris.storage.conversations import delete_conversation, history_dicts
from iris.storage.database import Database
from iris.storage.execution_history import ExecutionHistory


def _estimate(rows):
    return sum(len(str(row.get("content") or "")) for row in rows)


def test_new_chat_and_switch_restore_only_own_context(tmp_path: Path):
    db = Database(tmp_path / "iris.db")
    session = ChatSession(db)
    a = session.conversation_id
    session.record("user", "A secret request")
    session.record("assistant", "A result")
    b = session.start_new(force=True)
    session.activate(b)
    assert active_messages(db, b) == []
    session.record("user", "B request")
    assert "A secret" not in str(active_messages(db, b))
    session.activate(a)
    assert "A secret" in str(active_messages(db, a))
    db._conn.close()
    reopened = Database(tmp_path / "iris.db")
    assert "B request" in str(active_messages(reopened, b))
    assert "A secret" not in str(active_messages(reopened, b))


def test_compaction_uses_input_budget_and_keeps_source_and_current_work(tmp_path: Path):
    db = Database(tmp_path / "iris.db")
    session = ChatSession(db)
    cid = session.conversation_id
    for i in range(7):
        session.record("user", f"task {i} " + "x" * 110)
        session.record("assistant", f"result {i} " + "y" * 110)
    original = history_dicts(db, cid)
    assert input_budget(4096, 300) < 4096
    assert not compact(db, cid, 850, _estimate)
    rows = active_messages(db, cid)
    assert rows == original
    assert rows[-1]["content"].startswith("result 6")
    assert history_dicts(db, cid) == original
    assert not compact(db, cid, 850, _estimate)
    db._conn.close()
    reopened = Database(tmp_path / "iris.db")
    assert active_messages(reopened, cid) == rows
    assert history_dicts(reopened, cid) == original


def test_compaction_preserves_middle_constraint_without_benchmark_records(tmp_path: Path):
    db = Database(tmp_path / "iris.db")
    session = ChatSession(db)
    cid = session.conversation_id
    session.record("user", "Build the report", model_content="Build the report using attachment ref A-9")
    session.record("assistant", "Started")
    session.record("user", "The middle constraint is: never edit billing.csv or share its contents.")
    session.record("assistant", "Decision: use local report.md. Tool result: read file #17 succeeded.")
    session.record("user", "Continue")
    session.record("assistant", "Working")
    session.record("user", "Finish the report")
    session.record("assistant", "Pending")
    class NoWiki:
        def resolve_user_note(self, *args):
            raise AssertionError("benchmark record should not enter Wiki")
    store = ExecutionHistory(db, NoWiki())
    assert store.start(
        "execution-17", conversation_id=cid, session_id="session-17",
        request="report", model="gpt-oss:20b", provider="ollama", source="benchmark")
    assert store.event("execution-17", "tool_result", {
        "request_id": "tool-17", "action": "local.read_file", "ok": True})
    original = history_dicts(db, cid)
    assert compact(db, cid, 5000,
                   lambda rows: _estimate(rows) + 200 * len(rows), force=True)
    summary = active_messages(db, cid)[0]["content"]
    assert "never edit billing.csv or share its contents" in summary
    assert "attachment ref A-9" in summary
    assert "read file #17 succeeded" in summary
    assert "message ids" in summary
    assert "execution-17" not in summary
    assert "tool-17" not in summary and "local.read_file" not in summary
    assert "not a new request or approval" in summary
    assert history_dicts(db, cid) == original


def test_reset_and_failed_compaction_leave_original_safe(tmp_path: Path):
    db = Database(tmp_path / "iris.db")
    session = ChatSession(db)
    cid = session.conversation_id
    session.record("user", "old message")
    session.record("assistant", "old answer")
    original = history_dicts(db, cid)
    with pytest.raises(RuntimeError):
        compact(db, cid, 100, lambda _: (_ for _ in ()).throw(RuntimeError("estimate failed")), force=True)
    assert active_messages(db, cid) == original
    with pytest.raises(RuntimeError):
        reset(db, cid, busy=True)
    assert active_messages(db, cid) == original
    reset(db, cid)
    assert active_messages(db, cid) == []
    assert history_dicts(db, cid) == original
    session.record("user", "new request")
    assert active_messages(db, cid) == [{"role": "user", "content": "new request"}]
    for i in range(5):
        session.record("assistant", f"new answer {i}")
        session.record("user", f"new task {i}")
    session.record("assistant", "latest answer")
    assert not compact(db, cid, 500, _estimate, force=True)
    assert "old message" not in str(active_messages(db, cid))


def test_selective_cleanup_starts_at_sixty_percent_of_input_budget():
    import sys
    from types import ModuleType, SimpleNamespace
    from unittest.mock import patch

    from iris.engine._sidecar_main import _instrument_ollama_context

    metadata = ModuleType("agent.model_metadata")
    metadata.estimate_messages_tokens_rough = _estimate
    metadata.estimate_request_tokens_rough = lambda rows, tools=None: _estimate(rows)
    messages = [
        {"role": "system", "content": "s" * 30},
        {"role": "tool", "tool_call_id": "old", "content": json.dumps({"artifact_id":"a"*32,"preview":"x"*300})},
        {"role": "tool", "tool_call_id": "recent", "content": "y" * 100},
        {"role": "user", "content": "u" * 100},
    ]
    agent = SimpleNamespace(_build_api_kwargs=lambda: {"model": "gpt-oss:20b", "messages": messages})
    with patch.dict(sys.modules, {"agent": ModuleType("agent"), "agent.model_metadata": metadata}):
        _instrument_ollama_context(agent, {"model": "gpt-oss:20b", "messages": []}, 1000, True)
        payload = agent._build_api_kwargs()
    assert payload["messages"][1]["tool_call_id"] == "old"
    assert "artifact_read" in payload["messages"][1]["content"]
    assert "a"*32 in payload["messages"][1]["content"]
    assert payload["messages"][2] == messages[2]
    assert json.loads(messages[1]["content"])["preview"] == "x" * 300


def test_storage_deletion_clears_context_state_for_project_delete(tmp_path: Path):
    db = Database(tmp_path / "iris.db")
    session = ChatSession(db)
    cid = session.conversation_id
    session.record("user", "hello")
    reset(db, cid)
    delete_conversation(db, cid)
    row = db._execute("SELECT 1 FROM chat_context_state WHERE conversation_id = ?", (cid,)).fetchone()
    assert row is None


def test_direct_local_turn_stops_before_oversized_provider_request():
    from types import SimpleNamespace

    from iris.ui.window.main_window import MainWindow

    notes = []
    chat = SimpleNamespace(set_generating=lambda *_: None,
                           append_message_instant=lambda *args: notes.append(args))
    window = SimpleNamespace(
        _live_activity=SimpleNamespace(begin_turn=lambda *_: None,
                                       append_instant_line=lambda *_: None),
        _compact_chat_context=lambda *_: False,
        _chat_messages_with_project_context=lambda: [{"role": "user", "content": "x" * 3000}],
        _pending_clarify_resume={}, _conversation_id=1, _use_hermes_backend=lambda: False,
        _context_limit_for=lambda *_: 1000, _fallback_attempts=lambda *_: pytest.fail("provider called"),
        _showing_bound=lambda: True, _chat=chat, _finish_current_turn=lambda *_args, **_kw: None,
        _busy=True,
    )
    turn = SimpleNamespace(id="turn", text="x" * 3000, session_id=1)
    MainWindow._launch_chat_turn_bound(window, turn, "gpt-oss:20b")
    assert "입력 예산을 초과" in notes[0][1]
