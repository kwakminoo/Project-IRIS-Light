import json
from pathlib import Path

import pytest

from iris.knowledge.iris_wiki import IrisWiki
from iris.storage.database import Database
from iris.storage.execution_history import ExecutionHistory, ExecutionHistorySettings, save_execution_settings


@pytest.fixture
def history(tmp_path):
    db = Database(tmp_path / "app.db")
    wiki = IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki")
    save_execution_settings(db, ExecutionHistorySettings(enabled=True))
    store = ExecutionHistory(db, wiki)
    yield store
    store.close()
    db.close()


def start(store, identity="run", source="chat"):
    return store.start(identity, conversation_id=1, session_id="s", request="hello", model="m", provider="p", source=source)


def test_capacity_counts_wiki_but_excludes_benchmark(history):
    start(history)
    history.finish("run", "success", "done")
    row = history.list_runs()[0]
    expected = history._store().usage_bytes() + history.wiki.resolve_user_note(row["wiki_rel"]).stat().st_size
    assert history.usage()["bytes"] == expected
    start(history, "bench", source="benchmark")
    history.finish("bench", "success", "b" * 100000)
    history.flush()
    assert history.usage()["bytes"] == expected


def test_delete_active_and_queued_events_never_resurrect(history):
    start(history)
    for i in range(10):
        history.event("run", "result", {"text": "x" * 100000}, event_id=f"queued-{i}")
    assert history.delete("run")
    assert not history.event("run", "late", {"text": "late"})
    assert not history.finish("run", "success", "late")
    reopened = ExecutionHistory(history.db, history.wiki)
    try:
        assert reopened.list_runs() == []
        assert not reopened.start("run", conversation_id=1, session_id="s", request="late", model="m", provider="p")
        assert list(history.root.rglob("*.gz")) == []
        assert list((history.wiki.user_root / "history" / "executions").rglob("*.md")) == []
    finally:
        reopened.close()


def test_off_midrun_still_finishes_without_new_content(history):
    start(history)
    save_execution_settings(history.db, ExecutionHistorySettings(enabled=False))
    assert not history.event("run", "private", {"text": "not retained"})
    assert history.finish("run", "success", "not retained")
    assert history.list_runs()[0]["status"] == "success"
    assert "not retained" not in str(history.events("run"))


def test_small_events_stop_at_quota(history):
    save_execution_settings(history.db, ExecutionHistorySettings(enabled=True, max_storage_mb=1))
    start(history)
    for i in range(120):
        history.event("run", "result", {"text": f"{i}:" + "a" * 10000})
        history.flush()
    assert history.last_error == "quota_exceeded"
    assert history.usage()["bytes"] <= 1_000_000
    assert history.finish("run", "success", "done")
    assert history.list_runs()[0]["status"] == "success"
    assert history.list_runs()[0]["storage_status"] == "incomplete"


def test_v1_read_is_safe_and_originals_stay_unchanged(history):
    db = history.db
    db._execute("CREATE TABLE execution_runs(execution_id TEXT PRIMARY KEY,conversation_id INTEGER,session_id TEXT,model TEXT,provider TEXT,status TEXT,started_at TEXT,finished_at TEXT,wiki_rel TEXT,source TEXT,training_eligible INTEGER,schema_version INTEGER)")
    db._execute("CREATE TABLE execution_events(seq INTEGER PRIMARY KEY,execution_id TEXT,type TEXT,created_at TEXT,payload TEXT)")
    secret = "sk-" + "SYNTHETIC0123456789" * 3
    rel = "history/executions/2020-01-01/old.md"
    path = history.wiki.resolve_user_note(rel)
    path.parent.mkdir(parents=True)
    path.write_text("# " + secret, encoding="utf-8")
    db._execute("INSERT INTO execution_runs VALUES ('old',1,'s','m','p','success','2020-01-01','2020-01-01',?,'chat',0,1)", (rel,))
    payload = json.dumps({"text": secret})
    db._execute("INSERT INTO execution_events VALUES (1,'old','request','2020-01-01',?)", (payload,))
    db._commit()
    assert secret not in history.wiki.read_note(rel, allow_executions=True)
    assert secret not in str(history.wiki.list_notes(include_executions=True))
    assert history.events("old")[0]["storage_status"] == "legacy_unknown"
    history.prune()
    assert path.read_text(encoding="utf-8") == "# " + secret
    assert db._execute("SELECT payload FROM execution_events").fetchone()[0] == payload


def test_recover_dead_owner_orphan_and_corrupt_reference(history):
    start(history)
    history.flush()
    store = history._store()
    orphan = store.artifacts / "run" / ("a" * 64 + ".json.gz")
    orphan.parent.mkdir(exist_ok=True)
    orphan.write_bytes(b"orphan")
    with store.connection(write=True) as conn:
        conn.execute("UPDATE runs SET owner_pid=2147483646,owner_started=0 WHERE execution_id='run'")
    store.recover()
    assert store.get("run")["status"] == "interrupted"
    assert not orphan.exists()


def test_wiki_symlink_cannot_redirect_writes(history, tmp_path):
    target = history.wiki.user_root / "profile"
    link = history.wiki.user_root / "history" / "executions"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("host does not permit symlinks")
    start(history)
    history.finish("run", "success", "done")
    history.flush()
    assert list(target.rglob("run.md")) == []
    assert history.last_error == "storage_failed"


def test_failed_recording_and_full_queue_leave_explicit_status(history):
    start(history)
    history.flush()
    for _ in range(64):
        assert history._slots.acquire(blocking=False)
    try:
        assert not history.event("run", "not_admitted", {"text": "not saved"})
        assert history.finish("run", "success", "terminal body cannot be queued")
        assert history.list_runs()[0]["status"] == "success"
        assert history.list_runs()[0]["storage_status"] == "incomplete"
    finally:
        for _ in range(64):
            history._slots.release()


def test_redirected_wiki_path_rejected_without_symlink_privilege(history, monkeypatch):
    original = Path.is_symlink
    redirected = history.wiki.user_root / "history" / "executions"
    monkeypatch.setattr(Path, "is_symlink", lambda path: path == redirected or original(path))
    start(history)
    history.finish("run", "success", "done")
    history.flush()
    assert history.last_error == "storage_failed"
    assert not list(redirected.rglob("run.md"))


def test_execution_records_cannot_be_indexed_for_rag(history):
    from iris.knowledge.wiki_note_index import index_rel, iter_knowledge_files
    start(history)
    row = history.list_runs()[0]
    assert not iter_knowledge_files(history.wiki)
    assert index_rel(history.db, history.wiki, row["wiki_rel"]) == 0
    assert index_rel(history.db, history.wiki, "notes/../" + row["wiki_rel"]) == 0


def test_recording_off_creates_no_store_and_retention_preserves_active(history):
    save_execution_settings(history.db, ExecutionHistorySettings(enabled=False))
    assert not start(history)
    assert not history.root.exists()
    save_execution_settings(history.db, ExecutionHistorySettings(enabled=True))
    start(history, "old")
    history.finish("old", "success", "done")
    start(history, "active")
    history.flush()
    with history._store().connection(write=True) as conn:
        conn.execute("UPDATE runs SET started_at='2020-01-01'")
    history.prune()
    assert [r["execution_id"] for r in history.list_runs()] == ["active"]


def test_new_run_can_reclaim_completed_storage_before_admission(history):
    start(history, "old")
    history.finish("old", "success", "done")
    history.flush()
    store = history._store()
    # Lowering the limit must allow reclaiming completed history before a new start.
    with store.connection(write=True) as conn:
        conn.execute("UPDATE runs SET started_at='2020-01-01'")
    assert start(history, "new")
    assert [r["execution_id"] for r in history.list_runs()] == ["new"]


def test_delete_all_consumes_all_pages(history, monkeypatch):
    pages = [[{"execution_id": "first"}], [{"execution_id": "second"}], []]
    deleted = []
    monkeypatch.setattr(history, "list_runs", lambda **kw: pages.pop(0))
    monkeypatch.setattr(history, "delete", lambda identity: deleted.append(identity) or True)
    assert history.delete_all() == 2
    assert deleted == ["first", "second"]


def test_legacy_execution_metadata_is_not_injected_into_model_context(history):
    from iris.runtime.chat_session import ChatSession
    from iris.runtime.chat_context import active_messages, compact
    session = ChatSession(history.db)
    for _ in range(4):
        session.record("user", "ordinary question")
        session.record("assistant", "ordinary answer")
    history.db._execute("CREATE TABLE execution_runs(execution_id TEXT, conversation_id INTEGER, status TEXT, started_at TEXT)")
    history.db._execute("CREATE TABLE execution_events(execution_id TEXT, seq INTEGER, type TEXT, payload TEXT)")
    history.db._execute("INSERT INTO execution_runs VALUES ('legacy-private-reference',?,'success','2020')", (session.conversation_id,))
    history.db._commit()
    assert compact(history.db, session.conversation_id, 10000, lambda rows: len(str(rows)) + 200 * len(rows), force=True)
    messages = active_messages(history.db, session.conversation_id)
    assert "legacy-private-reference" not in str(messages)
    assert "ordinary question" in str(messages)
