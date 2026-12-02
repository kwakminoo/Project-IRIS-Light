from iris.knowledge.iris_wiki import IrisWiki
from iris.storage.database import Database
from iris.storage.execution_history import ExecutionHistory, ExecutionHistorySettings, load_execution_settings, save_execution_settings
import pytest


def test_opt_in_run_events_persist_in_wiki_and_delete_cleanly(tmp_path):
    db = Database(tmp_path / "iris.db")
    wiki = IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki")
    store = ExecutionHistory(db, wiki)
    assert load_execution_settings(db).enabled is False
    assert store.start("turn-1", conversation_id=7, session_id="s-1", request="make app.py", model="gpt-oss:20b", provider="ollama") is False
    assert store.list_runs() == []

    save_execution_settings(db, ExecutionHistorySettings(enabled=True, retention_days=30, max_runs=100))
    assert store.start("turn-1", conversation_id=7, session_id="s-1", request="make app.py", model="gpt-oss:20b", provider="ollama")
    assert store.event("turn-1", "tool_call", {"action": "project.write_file", "args": {"rel_path": "app.py", "content": "secret code"}})
    assert store.event("turn-1", "tool_result", {"action": "project.write_file", "ok": True, "path": "app.py"})
    assert store.finish("turn-1", "success", "Created app.py")
    assert [e["type"] for e in store.events("turn-1")] == ["request", "tool_call", "tool_result", "final_response"]
    assert store.list_runs()[0]["training_eligible"] is False
    assert store.list_runs()[0]["schema_version"] == 2
    notes = wiki.list_notes(include_executions=True)
    note = next(n for n in notes if "history/executions/" in n.rel_path)
    body = wiki.read_note(note.rel_path, allow_executions=True)
    assert "project.write_file" in body and "Created app.py" in body
    assert "secret code" not in body
    assert all("history/executions/" not in n.rel_path for n in wiki.list_notes())

    reopened = ExecutionHistory(Database(tmp_path / "iris.db"), wiki)
    assert reopened.list_runs()[0]["execution_id"] == "turn-1"
    assert reopened.delete("turn-1")
    assert reopened.list_runs() == []
    assert not note.rel_path in [n.rel_path for n in wiki.list_notes(include_executions=True)]


def test_sensitive_text_is_withheld_before_storage(tmp_path):
    db = Database(tmp_path / "iris.db")
    wiki = IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki")
    save_execution_settings(db, ExecutionHistorySettings(enabled=True))
    store = ExecutionHistory(db, wiki)
    assert store.start("turn-2", conversation_id=1, session_id="s", request="password=topsecret", model="m", provider="p")
    store.event("turn-2", "tool_result", {"stdout": "Authorization: Bearer verysecretvalue", "error_code": "denied"})
    store.finish("turn-2", "failed", "token=badsecret")
    all_text = str(store.events("turn-2")) + str(wiki.read_note(store.list_runs()[0]["wiki_rel"], allow_executions=True))
    assert "topsecret" not in all_text and "verysecretvalue" not in all_text and "badsecret" not in all_text


def test_incomplete_run_and_retention(tmp_path):
    db = Database(tmp_path / "iris.db")
    wiki = IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki")
    save_execution_settings(db, ExecutionHistorySettings(enabled=True, max_runs=1))
    store = ExecutionHistory(db, wiki)
    assert store.start("first", conversation_id=1, session_id="s", request="one", model="m", provider="p")
    assert store.list_runs()[0]["status"] == "running"
    assert store.start("second", conversation_id=1, session_id="s", request="two", model="m", provider="p")
    assert [r["execution_id"] for r in store.list_runs()] == ["second", "first"]
    assert store.finish("first", "success", "done")
    assert store.finish("second", "success", "done")
    assert [r["execution_id"] for r in store.list_runs()] == ["second"]
    assert store.delete_all() == 1
    assert store.list_runs() == []


def test_execution_note_is_not_in_default_wiki_context(tmp_path):
    db = Database(tmp_path / "iris.db")
    wiki = IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki")
    save_execution_settings(db, ExecutionHistorySettings(enabled=True))
    store = ExecutionHistory(db, wiki)
    assert store.start("turn", conversation_id=1, session_id="s", request="secret instruction", model="m", provider="p")
    rel = store.list_runs()[0]["wiki_rel"]
    assert all("history/executions/" not in note.rel_path for note in wiki.list_notes())
    try:
        wiki.read_note(rel)
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("execution note reached default read")
    try:
        wiki.write_user_note(rel, "overwrite")
    except ValueError:
        pass
    else:
        raise AssertionError("execution note can be overwritten via wiki")
    disguised = "user/other/../" + rel
    with pytest.raises(FileNotFoundError):
        wiki.read_note(disguised)
    with pytest.raises(ValueError):
        wiki.write_user_note(disguised, "overwrite")
    with pytest.raises(ValueError):
        wiki.delete_user_note(disguised)


def test_delete_keeps_record_if_wiki_copy_cannot_be_removed(tmp_path, monkeypatch):
    db = Database(tmp_path / "iris.db")
    wiki = IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki")
    save_execution_settings(db, ExecutionHistorySettings(enabled=True))
    store = ExecutionHistory(db, wiki)
    assert store.start("turn", conversation_id=1, session_id="s", request="hello", model="m", provider="p")
    note = wiki.resolve_user_note(store.list_runs()[0]["wiki_rel"])
    original_unlink = type(note).unlink

    def reject_unlink(path, *args, **kwargs):
        if path == note:
            raise PermissionError("locked")
        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr(type(note), "unlink", reject_unlink)
    with pytest.raises(PermissionError):
        store.delete("turn")
    assert store.list_runs()[0]["execution_id"] == "turn"


def test_safe_command_text_is_retained_and_secret_command_is_withheld(tmp_path):
    db = Database(tmp_path / "iris.db")
    wiki = IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki")
    save_execution_settings(db, ExecutionHistorySettings(enabled=True))
    store = ExecutionHistory(db, wiki)
    assert store.start("turn", conversation_id=1, session_id="s", request="hello", model="m", provider="p")
    store.event("turn", "tool_call", {"action": "shell.run", "args": {"command": "python -V"}})
    store.event("turn", "tool_call", {"action": "shell.run", "args": {"command": "echo api_key=SYNTHETIC-PRIVATE"}})
    assert "python -V" in str(store.events("turn"))
    assert "SYNTHETIC-PRIVATE" not in str(store.events("turn"))


def test_nested_api_keys_and_json_arguments_are_withheld(tmp_path):
    db = Database(tmp_path / "iris.db")
    wiki = IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki")
    save_execution_settings(db, ExecutionHistorySettings(enabled=True))
    store = ExecutionHistory(db, wiki)
    assert store.start("turn", conversation_id=1, session_id="s", request="hello", model="m", provider="p")
    store.event("turn", "tool_call", {"args": {"apiKey": "SENSITIVE-ALPHA", "authorization_header": "SENSITIVE-BETA", "arguments": '{"apiKey":"SENSITIVE-GAMMA","query":"safe"}'}})
    events = str(store.events("turn"))
    assert all(secret not in events for secret in ("SENSITIVE-ALPHA", "SENSITIVE-BETA", "SENSITIVE-GAMMA"))
    assert "safe" in events


def test_default_wiki_listing_excludes_symlink_to_execution_note(tmp_path):
    db = Database(tmp_path / "iris.db")
    wiki = IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki")
    save_execution_settings(db, ExecutionHistorySettings(enabled=True))
    store = ExecutionHistory(db, wiki)
    assert store.start("turn", conversation_id=1, session_id="s", request="hello", model="m", provider="p")
    note = wiki.resolve_user_note(store.list_runs()[0]["wiki_rel"])
    link = wiki.user_root / "profile" / "linked-execution.md"
    try:
        link.symlink_to(note)
    except OSError:
        assert all("history/executions/" not in item.rel_path for item in wiki.list_notes())
        return
    assert "user/profile/linked-execution.md" not in [item.rel_path for item in wiki.list_notes()]
