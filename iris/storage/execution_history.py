"""Opt-in, local execution events with a Wiki reading copy."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from iris.knowledge.iris_wiki import IrisWiki
from iris.storage.database import Database

_PREF = "execution_history_v1"
_SENSITIVE = re.compile(r"(?i)(password|passwd|secret|token|api[_-]?key|authorization|cookie|bearer|private[_-]?key)\s*[:= ]")
_EMAIL = re.compile(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b")
_ABS_PATH = re.compile(r"(?i)(?:[a-z]:\\|\\\\|/users/|/home/)")
_WITHHELD_KEYS = {"content", "body", "command", "stdout", "stderr", "password", "secret", "api_key", "authorization", "cookie", "credentials", "env", "headers", "reasoning", "thinking"}
_COUNT_METRICS = {"input_tokens", "generated_tokens", "reasoning_tokens", "max_generation_tokens", "max_tokens"}
_BOOL_METRICS = {"reasoning_tokens_separable", "token_limit_exceeded", "token_limit_reached"}
_TERMINAL = {"success", "failed", "cancelled", "interrupted"}


@dataclass(frozen=True)
class ExecutionHistorySettings:
    enabled: bool = False
    retention_days: int = 30
    max_runs: int = 500

    def __post_init__(self) -> None:
        object.__setattr__(self, "enabled", bool(self.enabled))
        object.__setattr__(self, "retention_days", max(1, min(365, int(self.retention_days))))
        object.__setattr__(self, "max_runs", max(1, min(10000, int(self.max_runs))))


def load_execution_settings(db: Database) -> ExecutionHistorySettings:
    try:
        raw = json.loads(db.get_preference(_PREF, "{}") or "{}")
        return ExecutionHistorySettings(**raw) if isinstance(raw, dict) else ExecutionHistorySettings()
    except (TypeError, ValueError, json.JSONDecodeError):
        return ExecutionHistorySettings()


def save_execution_settings(db: Database, settings: ExecutionHistorySettings) -> None:
    db.set_preference(_PREF, json.dumps(asdict(settings), sort_keys=True))


def _safe(value: Any, key: str = "") -> Any:
    normalized_key = re.sub(r"[^a-z0-9]", "", key.casefold())
    if key in _COUNT_METRICS:
        return value if value is None or type(value) is int and value >= 0 else None
    if key in _BOOL_METRICS:
        return value if value is None or type(value) is bool else None
    if key.casefold() in _WITHHELD_KEYS or any(word in normalized_key for word in ("password", "passwd", "secret", "token", "credential", "apikey", "authorization", "cookie", "privatekey", "accesskey")):
        return "[withheld]"
    if normalized_key == "arguments" and isinstance(value, str):
        try:
            return _safe(json.loads(value))
        except (TypeError, ValueError, json.JSONDecodeError):
            return "[withheld: unstructured arguments]"
    if isinstance(value, dict):
        return {str(k): _safe(v, str(k)) for k, v in value.items() if not str(k).startswith("_iris_")}
    if isinstance(value, list):
        return [_safe(v, key) for v in value[:50]]
    if isinstance(value, str):
        if _SENSITIVE.search(value) or _EMAIL.search(value) or _ABS_PATH.search(value):
            return "[withheld: sensitive text]"
        return value[:2000]
    if isinstance(value, (bool, int, float)) or value is None:
        return value
    return "[withheld: unsupported value]"


class ExecutionHistory:
    def __init__(self, db: Database, wiki: IrisWiki) -> None:
        self.db = db
        self.wiki = wiki

    def _schema(self) -> None:
        self.db._execute("""CREATE TABLE IF NOT EXISTS execution_runs (
            execution_id TEXT PRIMARY KEY, conversation_id INTEGER, session_id TEXT,
            model TEXT, provider TEXT, status TEXT, started_at TEXT, finished_at TEXT,
            wiki_rel TEXT, source TEXT NOT NULL DEFAULT 'chat', training_eligible INTEGER NOT NULL DEFAULT 0,
            schema_version INTEGER NOT NULL DEFAULT 1)""")
        columns = {row["name"] for row in self.db._execute("PRAGMA table_info(execution_runs)").fetchall()}
        if "schema_version" not in columns:
            self.db._execute("ALTER TABLE execution_runs ADD COLUMN schema_version INTEGER NOT NULL DEFAULT 1")
        if "source" not in columns:
            self.db._execute("ALTER TABLE execution_runs ADD COLUMN source TEXT NOT NULL DEFAULT 'chat'")
        self.db._execute("""CREATE TABLE IF NOT EXISTS execution_events (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, execution_id TEXT NOT NULL,
            type TEXT NOT NULL, created_at TEXT NOT NULL, payload TEXT NOT NULL)""")
        self.db._execute("CREATE INDEX IF NOT EXISTS idx_execution_events_run ON execution_events(execution_id, seq)")
        self.db._commit()

    def _exists(self) -> bool:
        return self.db._execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='execution_runs'").fetchone() is not None

    def start(self, execution_id: str, *, conversation_id: int, session_id: str, request: str, model: str, provider: str, source: str = "chat") -> bool:
        if (not load_execution_settings(self.db).enabled and source != "benchmark") or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", execution_id or ""):
            return False
        self._schema()
        now = datetime.now(timezone.utc).isoformat()
        rel = "" if source == "benchmark" else f"history/executions/{now[:10]}/{execution_id}.md"
        cur = self.db._execute(
            "INSERT OR IGNORE INTO execution_runs(execution_id, conversation_id, session_id, model, provider, status, started_at, finished_at, wiki_rel, source) VALUES(?, ?, ?, ?, ?, 'running', ?, '', ?, ?)",
            (execution_id, int(conversation_id), str(session_id), str(model), str(provider), now, rel, str(source)[:24]),
        )
        self.db._commit()
        if cur.rowcount != 1:
            return False
        self.event(execution_id, "request", {"text": request})
        self.prune()
        return True

    def event(self, execution_id: str, kind: str, payload: dict[str, Any]) -> bool:
        if not self._exists():
            return False
        row = self.db._execute("SELECT status, source FROM execution_runs WHERE execution_id=?", (execution_id,)).fetchone()
        if row is None or row["status"] != "running":
            return False
        if row["source"] != "benchmark" and not load_execution_settings(self.db).enabled:
            return False
        safe = _safe(payload)
        self.db._execute(
            "INSERT INTO execution_events(execution_id, type, created_at, payload) VALUES(?, ?, ?, ?)",
            (execution_id, str(kind)[:60], datetime.now(timezone.utc).isoformat(), json.dumps(safe, ensure_ascii=False, sort_keys=True)),
        )
        self.db._commit()
        self._render(execution_id)
        return True

    def finish(self, execution_id: str, status: str, final: str) -> bool:
        if status not in _TERMINAL or not self.event(execution_id, "final_response", {"text": final, "status": status}):
            return False
        self.db._execute(
            "UPDATE execution_runs SET status=?, finished_at=? WHERE execution_id=? AND status='running'",
            (status, datetime.now(timezone.utc).isoformat(), execution_id),
        )
        self.db._commit()
        self._render(execution_id)
        return True

    def list_runs(self, limit: int = 100) -> list[dict[str, Any]]:
        if not self._exists():
            return []
        rows = self.db._execute("SELECT * FROM execution_runs ORDER BY started_at DESC LIMIT ?", (max(1, min(limit, 1000)),)).fetchall()
        return [{**dict(row), "training_eligible": bool(row["training_eligible"])} for row in rows]

    def events(self, execution_id: str) -> list[dict[str, Any]]:
        if not self._exists():
            return []
        rows = self.db._execute("SELECT seq, type, created_at, payload FROM execution_events WHERE execution_id=? ORDER BY seq", (execution_id,)).fetchall()
        return [{"seq": row["seq"], "type": row["type"], "created_at": row["created_at"], "payload": json.loads(row["payload"])} for row in rows]

    def delete(self, execution_id: str) -> bool:
        if not self._exists():
            return False
        row = self.db._execute("SELECT wiki_rel FROM execution_runs WHERE execution_id=?", (execution_id,)).fetchone()
        if row is None:
            return False
        if row["wiki_rel"]:
            self.wiki.resolve_user_note(str(row["wiki_rel"])).unlink(missing_ok=True)
        self.db._execute("DELETE FROM execution_events WHERE execution_id=?", (execution_id,))
        self.db._execute("DELETE FROM execution_runs WHERE execution_id=?", (execution_id,))
        self.db._commit()
        return True

    def delete_all(self) -> int:
        total = 0
        while runs := self.list_runs(limit=1000):
            deleted = sum(self.delete(row["execution_id"]) for row in runs)
            total += deleted
            if not deleted:
                break
        return total

    def prune(self) -> None:
        if not self._exists():
            return
        settings = load_execution_settings(self.db)
        cutoff = (datetime.now(timezone.utc) - timedelta(days=settings.retention_days)).isoformat()
        rows = self.db._execute(
            "SELECT execution_id FROM execution_runs WHERE started_at < ? OR execution_id NOT IN (SELECT execution_id FROM execution_runs ORDER BY started_at DESC LIMIT ?)",
            (cutoff, settings.max_runs),
        ).fetchall()
        for row in rows:
            self.delete(str(row["execution_id"]))

    def _render(self, execution_id: str) -> None:
        row = self.db._execute("SELECT * FROM execution_runs WHERE execution_id=?", (execution_id,)).fetchone()
        if row is None:
            return
        if row["source"] == "benchmark":
            return  # ponytail: benchmark runs stay in SQLite; never expose answers to Wiki search.
        lines = [f"# Execution {execution_id}", "", f"- Status: {row['status']}", f"- Started: {row['started_at']}", f"- Model: {row['model']}", f"- Provider: {row['provider']}", f"- Source: {row['source']}", f"- Conversation: {row['conversation_id']}", "- Training eligible: false", ""]
        for event in self.events(execution_id):
            lines.extend((f"## {event['seq']} {event['type']}", "", f"`{event['created_at']}`", "", "```json", json.dumps(event["payload"], ensure_ascii=False, indent=2), "```", ""))
        path = self.wiki.resolve_user_note(str(row["wiki_rel"]))
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".md.tmp")
        tmp.write_text("\n".join(lines), encoding="utf-8")
        tmp.replace(path)
