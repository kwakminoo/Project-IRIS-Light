"""Opt-in execution history: sanitized V2 records and safe legacy projections."""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import time
import uuid
import weakref
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone

from iris.knowledge.iris_wiki import IrisWiki
from iris.storage.database import Database
from iris.storage.execution_privacy import sanitize
from iris.storage.execution_store import ExecutionStore, StoreFull, TERMINAL, now

_PREF = "execution_history_v1"


@dataclass(frozen=True)
class ExecutionHistorySettings:
    enabled: bool = False
    retention_days: int = 30
    max_runs: int = 500
    max_storage_mb: int = 2000

    def __post_init__(self):
        object.__setattr__(self, "enabled", bool(self.enabled))
        for key, low, high in (("retention_days", 1, 365), ("max_runs", 1, 10000), ("max_storage_mb", 1, 100000)):
            object.__setattr__(self, key, max(low, min(high, int(getattr(self, key)))))


def load_execution_settings(db: Database) -> ExecutionHistorySettings:
    try:
        raw = json.loads(db.get_preference(_PREF, "{}") or "{}")
        return ExecutionHistorySettings(**raw) if isinstance(raw, dict) else ExecutionHistorySettings()
    except (TypeError, ValueError):
        return ExecutionHistorySettings()


def save_execution_settings(db: Database, settings: ExecutionHistorySettings) -> None:
    db.set_preference(_PREF, json.dumps(asdict(settings), sort_keys=True))


def _safe(value, key=""):
    return sanitize({key: value})[0][key] if key else sanitize(value)[0]


class ExecutionHistory:
    def __init__(self, db: Database, wiki: IrisWiki):
        self.db, self.wiki = db, wiki
        self.root = db.path.parent / "execution-store"
        self._stores = {}
        self._active = {}
        self._deleted = set()
        self._lost = {}
        self._rendered = {}
        self._futures = set()
        self._lock = threading.RLock()
        self._slots = threading.BoundedSemaphore(64)
        self._writer = ThreadPoolExecutor(max_workers=1, thread_name_prefix="iris-history")
        weakref.finalize(self, self._writer.shutdown, False)
        self.last_error = ""
        self.wiki.execution_reader = self.render_text

    def _store(self, source="chat", create=True):
        namespace = "benchmark" if source == "benchmark" else "user"
        root = self.root / "benchmark" if namespace == "benchmark" else self.root
        if namespace not in self._stores:
            if not create and not (root / "execution_index.db").is_file():
                return None
            store = ExecutionStore(root)
            self._stores[namespace] = store
            store.recover(lambda run_id: self._remove_wiki(store, run_id))
        return self._stores[namespace]

    def _submit(self, run_id, action, *, terminal=False):
        reserved = not terminal
        if reserved and not self._slots.acquire(blocking=False):
            self.last_error = "queue_full"
            self._lost[run_id] = "queue_full"
            return None
        def work():
            try:
                result = action()
                if run_id in self._lost:
                    for store in self._stores.values():
                        store.mark_incomplete(run_id, self._lost[run_id])
                return result
            except Exception as exc:
                # Failure messages must never contain the payload or a secret-bearing exception.
                self.last_error = "quota_exceeded" if isinstance(exc, StoreFull) else "storage_failed"
                self._lost[run_id] = self.last_error
                for store in self._stores.values():
                    try:
                        store.mark_incomplete(run_id, self.last_error)
                    except Exception:
                        pass  # The UI remains the failure channel when the index is unavailable.
                return False
            finally:
                if reserved:
                    self._slots.release()
        try:
            future = self._writer.submit(work)
        except RuntimeError:
            if reserved:
                self._slots.release()
            self.last_error = "writer_closed"
            return None
        with self._lock:
            self._futures.add(future)
        def done(completed):
            with self._lock:
                self._futures.discard(completed)
        future.add_done_callback(done)
        return future

    def flush(self, timeout=3.0):
        with self._lock:
            futures = tuple(self._futures)
        if futures and wait(futures, timeout=timeout).not_done:
            self.last_error = "storage_timeout"
            return False
        return True

    def close(self):
        self.flush()
        self._writer.shutdown(wait=False)

    def recording_enabled(self, execution_id):
        return execution_id in self._active and execution_id not in self._deleted and (
            self._active[execution_id] == "benchmark" or load_execution_settings(self.db).enabled)

    def recorder(self, execution_id):
        def record(kind, payload):
            return self.event(execution_id, kind, payload)
        record.enabled = lambda: self.recording_enabled(execution_id)
        return record

    def start(self, execution_id, *, conversation_id, session_id, request, model, provider, source="chat"):
        if (not load_execution_settings(self.db).enabled and source != "benchmark") or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", execution_id or ""):
            return False
        if execution_id in self._active or execution_id in self._deleted:
            return False
        created = now()
        run = dict(execution_id=execution_id, conversation_id=conversation_id,
                   session_id=_safe(str(session_id))[:256], model=_safe(str(model))[:256],
                   provider=_safe(str(provider))[:80], source=source[:24], started_at=created,
                   wiki_rel="" if source == "benchmark" else f"history/executions/{created[:10]}/{execution_id}.md")
        settings = load_execution_settings(self.db)
        def begin():
            store = self._store(source)
            self._prune(store, required=300000)
            return store.start(run, max_bytes=settings.max_storage_mb * 1_000_000 - self._wiki_bytes(store))
        future = self._submit(execution_id, begin)
        if future is None:
            return False
        try:
            if not future.result(timeout=1):
                return False
        except TimeoutError:
            self.last_error = "storage_timeout"
            self._lost[execution_id] = "storage_timeout"
            self._submit(execution_id, lambda: self._store(source).finish(execution_id, "interrupted"), terminal=True)
            return False
        self._active[execution_id] = source
        self.event(execution_id, "request", {"actor": "user", "text": request, "source": source})
        return True

    def event(self, execution_id, kind, payload, *, event_id=None):
        if not self.recording_enabled(execution_id):
            return False
        try:
            safe, metadata = sanitize(payload)
        except Exception:
            self.last_error = "sanitization_failed"
            self._lost[execution_id] = "sanitization_failed"
            return False
        if not isinstance(safe, dict):
            safe = {"value": safe}
        source = self._active[execution_id]
        identity = event_id or uuid.uuid4().hex
        settings = load_execution_settings(self.db)
        def save():
            if execution_id in self._deleted:
                return False
            store = self._store(source)
            budget = settings.max_storage_mb * 1_000_000 - self._wiki_bytes(store)
            try:
                result = store.append(execution_id, identity, str(_safe(kind))[:60], safe, metadata, max_bytes=budget)
            except StoreFull:
                self._prune(store, required=len(json.dumps(safe).encode()) * 2 + 300000)
                result = store.append(execution_id, identity, str(_safe(kind))[:60], safe, metadata,
                                      max_bytes=settings.max_storage_mb * 1_000_000 - self._wiki_bytes(store))
            if result and time.monotonic() - self._rendered.get(execution_id, 0) >= 1:
                self._render(store, execution_id)
            return result
        return self._submit(execution_id, save) is not None

    def finish(self, execution_id, status, final):
        if status not in TERMINAL or execution_id not in self._active:
            return False
        if not self.recording_enabled(execution_id):
            self._lost[execution_id] = "recording_disabled"
        self.event(execution_id, "final_response", {"actor": "host", "representation": "display", "text": final, "status": status})
        source = self._active.pop(execution_id)
        def finish():
            if execution_id in self._deleted:
                return False
            store = self._store(source)
            result = store.finish(execution_id, status)
            self._render(store, execution_id)
            self._prune(store)
            return result
        return self._submit(execution_id, finish, terminal=True) is not None

    def _legacy_exists(self):
        return self.db._execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='execution_runs'").fetchone() is not None

    def _legacy_runs(self):
        if not self._legacy_exists():
            return []
        rows = self.db._execute("SELECT * FROM execution_runs ORDER BY started_at DESC").fetchall()
        return [{**_safe(dict(r)), "training_eligible": False, "storage_status": "legacy_unknown"} for r in rows]

    def list_runs(self, limit=100, *, include_benchmark=False):
        if not self.flush():
            return []
        runs = self._legacy_runs()
        try:
            for source in (("chat", "benchmark") if include_benchmark else ("chat",)):
                store = self._store(source, create=False)
                if store:
                    runs.extend(store.runs(limit=10000))
        except (OSError, ValueError, sqlite3.Error):
            self.last_error = "storage_failed"
        return sorted((r for r in runs if include_benchmark or r.get("source") != "benchmark"),
                      key=lambda r: r["started_at"], reverse=True)[:max(1, min(limit, 10000))]

    def events(self, execution_id):
        if not self.flush():
            return []
        for source in ("chat", "benchmark"):
            store = self._store(source, create=False)
            if store and store.get(execution_id):
                return store.events(execution_id)
        if not self._legacy_exists():
            return []
        rows = self.db._execute("SELECT seq,type,created_at,payload FROM execution_events WHERE execution_id=? ORDER BY seq", (execution_id,)).fetchall()
        result = []
        for row in rows:
            try:
                payload = _safe(json.loads(row["payload"]))
            except (ValueError, TypeError):
                payload = {"omitted": "legacy_unreadable"}
            result.append(dict(seq=row["seq"], type=_safe(row["type"]), created_at=row["created_at"],
                               payload=payload, storage_status="legacy_unknown", training_eligible=False))
        return result

    def _remove_wiki(self, store, run_id):
        row = store.get(run_id)
        if row and row["wiki_rel"]:
            self._wiki_path(row["wiki_rel"], run_id).unlink(missing_ok=True)

    def _wiki_path(self, rel, run_id):
        if not re.fullmatch(r"history/executions/\d{4}-\d{2}-\d{2}/[A-Za-z0-9_-]{1,80}\.md", rel):
            raise ValueError("invalid execution wiki path")
        if rel.rsplit("/", 1)[-1] != run_id + ".md":
            raise ValueError("wiki preview belongs to another run")
        path = self.wiki.user_root
        for part in rel.split("/"):
            path = path / part
            if path.is_symlink() or path.is_junction():
                raise ValueError("redirected execution wiki path")
        return path

    def delete(self, execution_id):
        self._deleted.add(execution_id)
        self._active.pop(execution_id, None)
        if not self.flush():
            return False
        for source in ("chat", "benchmark"):
            store = self._store(source, create=False)
            if store and store.get(execution_id):
                return store.delete(execution_id, lambda run_id: self._remove_wiki(store, run_id))
        if not self._legacy_exists():
            return False
        row = self.db._execute("SELECT wiki_rel FROM execution_runs WHERE execution_id=?", (execution_id,)).fetchone()
        if row is None:
            return False
        if row["wiki_rel"]:
            self._wiki_path(row["wiki_rel"], execution_id).unlink(missing_ok=True)
        self.db._execute("DELETE FROM execution_events WHERE execution_id=?", (execution_id,))
        self.db._execute("DELETE FROM execution_runs WHERE execution_id=?", (execution_id,))
        self.db._commit()
        return True

    def delete_all(self):
        count = 0
        while rows := self.list_runs(limit=10000):
            for row in rows:
                if not self.delete(row["execution_id"]):
                    return count
                count += 1
        return count

    def _wiki_bytes(self, store):
        if store.root.name == "benchmark":
            return 0
        total = 0
        for row in store.runs(limit=10000):
            if row["wiki_rel"]:
                path = self._wiki_path(row["wiki_rel"], row["execution_id"])
                if path.is_file():
                    total += path.stat().st_size
        return total

    def _prune(self, store, required=0):
        settings = load_execution_settings(self.db)
        cutoff = (datetime.now(timezone.utc) - timedelta(days=settings.retention_days)).isoformat()
        runs = store.runs(limit=10000)
        completed = [r for r in runs if r["status"] in TERMINAL]
        keep = {r["execution_id"] for r in completed[:settings.max_runs]}
        for row in reversed(completed):
            if row["started_at"] < cutoff or row["execution_id"] not in keep or store.usage_bytes() + self._wiki_bytes(store) + required > settings.max_storage_mb * 1_000_000:
                store.delete(row["execution_id"], lambda run_id: self._remove_wiki(store, run_id))

    def prune(self):
        if self.flush():
            store = self._store(create=False)
            if store:
                self._prune(store)

    def usage(self):
        self.flush()
        store = self._store(create=False)
        return {"bytes": store.usage_bytes() + self._wiki_bytes(store) if store else 0, "error": self.last_error,
                "limit_bytes": load_execution_settings(self.db).max_storage_mb * 1_000_000}

    def render_text(self, execution_id, *, detail=False):
        rows = self.list_runs(limit=10000, include_benchmark=True)
        row = next((r for r in rows if r["execution_id"] == execution_id), None)
        if row is None:
            return "[실행 기록을 안전하게 읽을 수 없습니다.]"
        store = self._store(row.get("source", "chat"), create=False)
        events = store.events(execution_id, preview=not detail, limit=100 if not detail else None) if store and store.get(execution_id) else self.events(execution_id)
        row["event_count"] = self.detail_count(execution_id)
        return self._text(row, events, detail=detail)

    def detail_count(self, execution_id):
        if not self.flush():
            return 0
        store = self._store(create=False)
        if store and store.get(execution_id):
            return store.event_count(execution_id)
        return len(self.events(execution_id))

    def detail_event(self, execution_id, index):
        if not self.flush():
            return {}
        store = self._store(create=False)
        rows = store.events(execution_id, limit=1, offset=index) if store and store.get(execution_id) else self.events(execution_id)[index:index + 1]
        return rows[0] if rows else {}

    @staticmethod
    def _text(row, events, *, detail=False):
        lines = [f"# Execution {row['execution_id']}", "",
                 f"- Status: {row['status']}", f"- Started: {row['started_at']}",
                 f"- Model: {row['model']}", f"- Provider: {row['provider']}",
                 f"- Source: {row.get('source', 'unknown')}", "- Training eligible: false",
                 f"- Completeness: {row.get('storage_status', 'legacy_unknown')}",
                 f"- Omission reason: {row.get('omission_reason') or 'none'}", ""]
        if row.get("event_count", len(events)) > len(events):
            lines.append(f"- 미리보기 이벤트 {len(events)}/{row['event_count']} · 상세 열람에서 전체 확인")
        for event in events:
            text = event.get("preview") if not detail else None
            text = text if text is not None else json.dumps(event["payload"], ensure_ascii=False, indent=2)
            if not detail and (len(text) > 2000 or event.get("stored_bytes", 0) > len(text.encode("utf-8"))):
                text = text[:2000] + "\n[미리보기 2,000자 · 앱에서 상세 열람]"
            lines.extend((f"## {event['seq']} {event['type']}", "",
                          f"State: {event.get('storage_status', 'complete')}; masked={event.get('masked', False)}; truncated={event.get('truncated', False)}; reason={event.get('omission_reason')}",
                          "", text, ""))
        return "\n".join(lines)

    def _render(self, store, execution_id):
        row = store.get(execution_id)
        if not row or row["source"] == "benchmark" or row["status"] in {"deleted", "deleting"} or execution_id in self._deleted:
            return
        row["event_count"] = store.event_count(execution_id)
        text = self._text(row, store.events(execution_id, preview=True, limit=100))
        path = self._wiki_path(row["wiki_rel"], execution_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        budget = load_execution_settings(self.db).max_storage_mb * 1_000_000 - self._wiki_bytes(store)
        store._reserve(len(text.encode("utf-8")), budget, terminal=True)
        tmp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
        try:
            tmp.write_text(text, encoding="utf-8")
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
        self._rendered[execution_id] = time.monotonic()
