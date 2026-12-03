"""V2 index and bounded GZIP artifacts. Callers supply already sanitized values."""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from iris import __version__

INLINE_BYTES = 64 * 1024
EVENT_BYTES = 4 * 1024 * 1024
RUN_BYTES = 64 * 1024 * 1024
DEFAULT_BYTES = 2_000_000_000
RESERVE_BYTES = 256 * 1024
TERMINAL = {"success", "completed", "blocked", "needs_user_input", "partial", "unverified", "failed", "cancelled", "interrupted"}
_ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def encode(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")


class StoreFull(OSError):
    pass


class ExecutionStore:
    def __init__(self, root: Path) -> None:
        self.root = Path(root).absolute()
        if self.root.is_symlink() or self.root.is_junction():
            raise ValueError("execution store cannot be a symlink")
        self.root.mkdir(parents=True, exist_ok=True)
        self.artifacts = self.root / "artifacts"
        self.path = self.root / "execution_index.db"
        if self.artifacts.is_symlink() or self.artifacts.is_junction() or self.path.is_symlink():
            raise ValueError("execution store path is redirected")
        self.artifacts.mkdir(exist_ok=True)
        self._lock = threading.RLock()
        with self.connection() as conn:
            conn.execute("PRAGMA auto_vacuum=INCREMENTAL")
        with self.connection(write=True) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS runs (
                    execution_id TEXT PRIMARY KEY, conversation_id INTEGER, session_id TEXT,
                    model TEXT, provider TEXT, source TEXT, started_at TEXT, finished_at TEXT,
                    status TEXT NOT NULL, wiki_rel TEXT NOT NULL, owner_pid INTEGER,
                    owner_started REAL, stored_bytes INTEGER NOT NULL DEFAULT 0,
                    storage_status TEXT NOT NULL DEFAULT 'complete',
                    schema_version INTEGER NOT NULL DEFAULT 2,
                    training_eligible INTEGER NOT NULL DEFAULT 0 CHECK(training_eligible=0));
                CREATE TABLE IF NOT EXISTS events (
                    event_id TEXT PRIMARY KEY, execution_id TEXT NOT NULL REFERENCES runs(execution_id),
                    seq INTEGER NOT NULL, type TEXT NOT NULL, created_at TEXT NOT NULL,
                    payload TEXT, artifact_ref TEXT, sha256 TEXT, stored_bytes INTEGER NOT NULL,
                    metadata TEXT NOT NULL, UNIQUE(execution_id,seq));
                CREATE INDEX IF NOT EXISTS events_run ON events(execution_id,seq);
            """)
            columns = {row[1] for row in conn.execute("PRAGMA table_info(runs)")}
            for column in ("code_version", "code_revision", "model_version", "omission_reason"):
                if column not in columns:
                    conn.execute(f"ALTER TABLE runs ADD COLUMN {column} TEXT")

    @contextmanager
    def connection(self, *, write=False):
        with self._lock:
            if self.root.is_symlink() or self.root.is_junction() or self.path.is_symlink():
                raise ValueError("redirected index")
            conn = sqlite3.connect(self.path, timeout=0.25)
            conn.row_factory = sqlite3.Row
            try:
                conn.execute("PRAGMA foreign_keys=ON")
                if write:
                    conn.execute("BEGIN IMMEDIATE")
                yield conn
                if write:
                    conn.commit()
            except BaseException:
                conn.rollback()
                raise
            finally:
                conn.close()

    def usage_bytes(self) -> int:
        return sum(p.stat().st_size for p in self.root.rglob("*")
                   if p.relative_to(self.root).parts[0] != "benchmark" and p.is_file() and not p.is_symlink())

    def _reserve(self, size: int, max_bytes: int, *, terminal=False) -> None:
        reserve = 0 if terminal else RESERVE_BYTES
        if self.usage_bytes() + size + reserve > max_bytes:
            raise StoreFull("execution quota exceeded")

    def artifact_path(self, ref: str, run_id=None) -> Path:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}/[a-f0-9]{64}\.json\.gz", ref):
            raise ValueError("invalid artifact reference")
        if run_id is not None and not ref.startswith(run_id + "/"):
            raise ValueError("artifact belongs to another run")
        path = self.artifacts / ref
        if self.artifacts.is_symlink() or self.artifacts.is_junction() or path.parent.is_symlink() or path.parent.is_junction() or path.is_symlink():
            raise ValueError("redirected artifact")
        if not path.resolve().is_relative_to(self.artifacts.resolve()):
            raise ValueError("artifact outside store")
        return path

    def start(self, run: dict, *, max_bytes=DEFAULT_BYTES) -> bool:
        if not _ID.fullmatch(run["execution_id"]):
            return False
        owner_started = None
        try:
            import psutil
            owner_started = psutil.Process().create_time()
        except ImportError:
            pass  # ponytail: without optional psutil, recovery never guesses process death.
        with self.connection(write=True) as conn:
            self._reserve(16384, max_bytes)
            cursor = conn.execute("""INSERT OR IGNORE INTO runs
                (execution_id,conversation_id,session_id,model,provider,source,started_at,
                 finished_at,status,wiki_rel,owner_pid,owner_started,code_version)
                VALUES (?,?,?,?,?,?,?,'','running',?,?,?,?)""",
                tuple(run.get(k) for k in ("execution_id", "conversation_id", "session_id", "model", "provider", "source", "started_at"))
                + (run.get("wiki_rel", ""), os.getpid(), owner_started, __version__))
            return cursor.rowcount == 1

    def append(self, run_id: str, event_id: str, kind: str, payload: dict, metadata: dict,
               *, max_bytes=DEFAULT_BYTES) -> bool:
        data = encode(payload)
        if len(data) > EVENT_BYTES:
            raise ValueError("payload exceeds sanitized event budget")
        with self.connection(write=True) as conn:
            row = conn.execute("SELECT status,stored_bytes FROM runs WHERE execution_id=?", (run_id,)).fetchone()
            if row is None or row["status"] != "running":
                return False
            if conn.execute("SELECT 1 FROM events WHERE event_id=?", (event_id,)).fetchone():
                return False
            metadata = dict(metadata)
            metadata.update(schema_version=2, training_eligible=False, event_sequence=None, event_type=kind,
                            request_id=payload.get("request_id"), tool_call_id=payload.get("tool_call_id"),
                            tool_name=payload.get("tool_name") or payload.get("action"))
            if row["stored_bytes"] + len(data) > RUN_BYTES:
                data = b"{}"
                metadata.update(storage_status="omitted", omission_reason="run_limit_exceeded", stored_length=len(data), fields={})
            metadata["preview"] = data.decode("utf-8")[:2000]
            self._reserve(len(data) * 2 + len(encode(metadata)) + 16384, max_bytes)
            digest = hashlib.sha256(data).hexdigest()
            ref = None
            if len(data) > INLINE_BYTES:
                ref = f"{run_id}/{hashlib.sha256(event_id.encode()).hexdigest()}.json.gz"
                path = self.artifact_path(ref)
                path.parent.mkdir(exist_ok=True)
                tmp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
                try:
                    packed = gzip.compress(data, mtime=0)
                    with tmp.open("xb") as stream:
                        stream.write(packed)
                        stream.flush()
                        os.fsync(stream.fileno())
                    tmp.replace(path)
                finally:
                    tmp.unlink(missing_ok=True)
            seq = conn.execute("SELECT coalesce(max(seq),0)+1 FROM events WHERE execution_id=?", (run_id,)).fetchone()[0]
            metadata["event_sequence"] = seq
            conn.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?)",
                         (event_id, run_id, seq, kind, now(), None if ref else data.decode(), ref, digest, len(data), encode(metadata).decode()))
            incomplete = metadata.get("storage_status", "complete") != "complete"
            conn.execute("UPDATE runs SET stored_bytes=stored_bytes+?, storage_status=CASE WHEN ? THEN 'incomplete' ELSE storage_status END WHERE execution_id=?",
                         (len(data), incomplete, run_id))
            return True

    def finish(self, run_id: str, status: str) -> bool:
        if status not in TERMINAL:
            return False
        with self.connection(write=True) as conn:
            return conn.execute("UPDATE runs SET status=?,finished_at=? WHERE execution_id=? AND status='running'",
                                (status, now(), run_id)).rowcount == 1

    def mark_incomplete(self, run_id: str, reason="storage_failed") -> None:
        with self.connection(write=True) as conn:
            conn.execute("UPDATE runs SET storage_status='incomplete',omission_reason=? WHERE execution_id=? AND status!='deleted'", (reason, run_id))

    def runs(self, limit=1000, *, include_deleted=False) -> list[dict]:
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM runs WHERE (? OR status!='deleted') ORDER BY started_at DESC LIMIT ?",
                                (include_deleted, max(1, min(limit, 10000)))).fetchall()
        return [{**dict(row), "training_eligible": False} for row in rows]

    def get(self, run_id: str) -> dict | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM runs WHERE execution_id=?", (run_id,)).fetchone()
            return dict(row) if row else None

    def event_count(self, run_id: str) -> int:
        with self.connection() as conn:
            return conn.execute("SELECT count(*) FROM events WHERE execution_id=?", (run_id,)).fetchone()[0]

    def events(self, run_id: str, *, limit=None, offset=0, preview=False) -> list[dict]:
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM events WHERE execution_id=? ORDER BY seq LIMIT ? OFFSET ?", (run_id, -1 if limit is None else max(1, min(limit, 10000)), max(0, offset))).fetchall()
        result = []
        for row in rows:
            event = dict(row)
            event.update(json.loads(event.pop("metadata")))
            if preview:
                event["payload"] = {}
                result.append(event)
                continue
            try:
                if row["artifact_ref"]:
                    with gzip.open(self.artifact_path(row["artifact_ref"], run_id), "rb") as stream:
                        data = stream.read(EVENT_BYTES + 1)
                    if len(data) > EVENT_BYTES:
                        raise ValueError("artifact size")
                else:
                    data = row["payload"].encode()
                if hashlib.sha256(data).hexdigest() != row["sha256"]:
                    raise ValueError("artifact hash")
                event["payload"] = json.loads(data)
            except (OSError, EOFError, ValueError, TypeError):
                event.update(payload={}, storage_status="artifact_corrupt", omission_reason="artifact_unavailable_or_corrupt")
            result.append(event)
        return result

    def delete(self, run_id: str, remove_wiki=None) -> bool:
        with self.connection(write=True) as conn:
            row = conn.execute("SELECT * FROM runs WHERE execution_id=?", (run_id,)).fetchone()
            if row is None or row["status"] == "deleted":
                return False
            conn.execute("UPDATE runs SET status='deleting' WHERE execution_id=?", (run_id,))
        with self.connection(write=True) as conn:
            for row in conn.execute("SELECT artifact_ref FROM events WHERE execution_id=? AND artifact_ref IS NOT NULL", (run_id,)):
                self.artifact_path(row[0], run_id).unlink(missing_ok=True)
            if remove_wiki:
                remove_wiki(run_id)
            conn.execute("DELETE FROM events WHERE execution_id=?", (run_id,))
            # ponytail: retain small, quota-accounted tombstones against delayed delivery and ID reuse.
            conn.execute("UPDATE runs SET status='deleted',finished_at=?,stored_bytes=0,wiki_rel='',session_id=NULL,model=NULL,provider=NULL WHERE execution_id=?", (now(), run_id))
        with self.connection(write=True) as conn:
            conn.execute("PRAGMA incremental_vacuum(256)")
        return True

    def recover(self, remove_wiki=None) -> None:
        try:
            import psutil
        except ImportError:
            psutil = None
        for row in self.runs(include_deleted=True, limit=10000):
            if row["status"] == "deleting":
                self.delete(row["execution_id"], remove_wiki)
            elif row["status"] == "running" and psutil is not None:
                try:
                    alive = psutil.Process(row["owner_pid"]).create_time() == row["owner_started"]
                except psutil.NoSuchProcess:
                    alive = False
                except psutil.AccessDenied:
                    continue
                if not alive:
                    self.mark_incomplete(row["execution_id"], "owner_interrupted")
                    self.finish(row["execution_id"], "interrupted")
        with self.connection(write=True) as conn:
            refs = {row[0] for row in conn.execute("SELECT artifact_ref FROM events WHERE artifact_ref IS NOT NULL")}
            for path in self.artifacts.glob("*/*"):
                if path.is_symlink() or path.parent.is_symlink() or path.parent.is_junction() or not path.is_file():
                    continue
                if path.relative_to(self.artifacts).as_posix() not in refs:
                    path.unlink()
