import gzip
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from iris.storage.execution_store import ExecutionStore


def run(execution_id="run"):
    return dict(execution_id=execution_id, conversation_id=1, session_id="s", model="m", provider="p", source="chat", wiki_rel="", started_at="2026-12-02T00:00:00+00:00")


def test_artifact_roundtrip_single_source_and_dedup(tmp_path):
    store = ExecutionStore(tmp_path)
    assert store.start(run())
    payload = {"text": "가😀a" * 30000}
    assert store.append("run", "event-1", "tool_result", payload, {})
    assert not store.append("run", "event-1", "tool_result", payload, {})
    event = store.events("run")[0]
    assert event["payload"] == payload
    assert event["artifact_ref"]
    assert json.loads(gzip.decompress((store.artifacts / event["artifact_ref"]).read_bytes())) == payload
    assert ExecutionStore(tmp_path).events("run")[0]["payload"] == payload
    with store.connection() as conn:
        assert conn.execute("SELECT payload FROM events").fetchone()[0] is None


def test_concurrent_sequences_and_terminal_state(tmp_path):
    store = ExecutionStore(tmp_path)
    store.start(run())
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert all(pool.map(lambda i: store.append("run", f"e-{i}", "tool", {"i": i}, {}), range(20)))
    assert [e["seq"] for e in store.events("run")] == list(range(1, 21))
    assert store.finish("run", "success")
    assert not store.append("run", "late", "tool", {}, {})


def test_failed_file_never_commits_reference_and_corruption_is_explicit(tmp_path, monkeypatch):
    store = ExecutionStore(tmp_path)
    store.start(run())
    with monkeypatch.context() as patch:
        patch.setattr(gzip, "compress", lambda *a, **kw: (_ for _ in ()).throw(OSError("synthetic disk full")))
        with pytest.raises(OSError):
            store.append("run", "bad", "result", {"text": "a" * 100000}, {})
    assert store.events("run") == []
    store.append("run", "good", "result", {"text": "a" * 100000}, {})
    event = store.events("run")[0]
    (store.artifacts / event["artifact_ref"]).write_bytes(b"bad gzip")
    assert store.events("run")[0]["storage_status"] == "artifact_corrupt"


def test_versions_and_event_identity_are_explicit(tmp_path):
    from iris import __version__
    store = ExecutionStore(tmp_path)
    store.start(run())
    row = store.get("run")
    assert row["code_version"] == __version__
    assert row["model_version"] is None and row["code_revision"] is None
    store.append("run", "e", "tool_call", {"request_id": "r", "tool_call_id": "t", "action": "search"}, {})
    event = store.events("run")[0]
    assert event["event_sequence"] == event["seq"] == 1
    assert event["event_type"] == "tool_call"
    assert event["request_id"] == "r" and event["tool_call_id"] == "t"
    assert event["tool_name"] == "search"


@pytest.mark.parametrize("failure", ["missing", "hash", "oversized", "traversal"])
def test_invalid_artifacts_are_explicit_and_bounded(tmp_path, failure):
    store = ExecutionStore(tmp_path)
    store.start(run())
    store.append("run", "e", "result", {"text": "a" * 100000}, {})
    event = store.events("run")[0]
    path = store.artifact_path(event["artifact_ref"])
    if failure == "missing":
        path.unlink()
    elif failure == "hash":
        path.write_bytes(gzip.compress(b'{"text":"altered"}'))
    elif failure == "oversized":
        path.write_bytes(gzip.compress(b"x" * (4 * 1024 * 1024 + 1)))
    else:
        with store.connection(write=True) as conn:
            conn.execute("UPDATE events SET artifact_ref='../outside.gz'")
    assert store.events("run")[0]["omission_reason"] == "artifact_unavailable_or_corrupt"


def test_multiple_store_instances_keep_runs_and_sequences_isolated(tmp_path):
    stores = [ExecutionStore(tmp_path), ExecutionStore(tmp_path)]
    for i in range(2):
        stores[i].start(run(f"run-{i}"))
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert all(pool.map(lambda i: stores[i % 2].append(f"run-{i % 2}", f"e-{i}", "result", {"i": i}, {}), range(20)))
    for i in range(2):
        events = stores[i].events(f"run-{i}")
        assert [e["seq"] for e in events] == list(range(1, 11))
        assert all(e["payload"]["i"] % 2 == i for e in events)


def test_run_limit_drops_preview_too_and_marks_actual_stored_length(tmp_path, monkeypatch):
    import iris.storage.execution_store as module
    monkeypatch.setattr(module, "RUN_BYTES", 10)
    store = ExecutionStore(tmp_path)
    store.start(run())
    store.append("run", "e", "result", {"text": "safe but over budget"}, {"stored_length": 100})
    event = store.events("run")[0]
    assert event["payload"] == {} and "safe but" not in event["preview"]
    assert event["stored_length"] == 2
    assert event["storage_status"] == "omitted"


def test_corrupt_cross_run_reference_cannot_delete_another_runs_artifact(tmp_path):
    store = ExecutionStore(tmp_path)
    for identity in ("first", "second"):
        store.start(run(identity))
        store.append(identity, identity, "result", {"text": "x" * 100000}, {})
    second = store.events("second")[0]
    with store.connection(write=True) as conn:
        conn.execute("UPDATE events SET artifact_ref=? WHERE execution_id='first'", (second["artifact_ref"],))
    assert store.events("first")[0]["storage_status"] == "artifact_corrupt"
    with pytest.raises(ValueError):
        store.delete("first")
    assert store.artifact_path(second["artifact_ref"]).is_file()
