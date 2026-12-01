"""Per-chat model context; chat_messages remains the unmodified transcript."""

from __future__ import annotations

import json
from collections.abc import Callable

from iris.context_budget import COMPACT_AT, PRUNE_AT, TARGET_AFTER_COMPACT, input_budget
from iris.storage.conversations import list_messages
from iris.storage.database import Database


def _ensure(db: Database) -> None:
    db._execute("""CREATE TABLE IF NOT EXISTS chat_context_state (
        conversation_id INTEGER PRIMARY KEY, base_id INTEGER NOT NULL DEFAULT 0,
        cutoff_id INTEGER NOT NULL DEFAULT 0,
        summary TEXT NOT NULL DEFAULT ''
    )""")
    columns = {str(row["name"]) for row in db._execute("PRAGMA table_info(chat_context_state)")}
    if "base_id" not in columns:
        db._execute("ALTER TABLE chat_context_state ADD COLUMN base_id INTEGER NOT NULL DEFAULT 0")
    if "auto_compact" not in columns:
        db._execute("ALTER TABLE chat_context_state ADD COLUMN auto_compact INTEGER NOT NULL DEFAULT 1")
    if "compact_count" not in columns:
        db._execute("ALTER TABLE chat_context_state ADD COLUMN compact_count INTEGER NOT NULL DEFAULT 0")
    db._commit()


def context_settings(db: Database, conversation_id: int) -> tuple[bool, int]:
    _ensure(db)
    row = db._execute("SELECT auto_compact, compact_count FROM chat_context_state WHERE conversation_id=?",
                      (int(conversation_id),)).fetchone()
    return (bool(row["auto_compact"]), int(row["compact_count"])) if row else (True, 0)


def set_auto_compact(db: Database, conversation_id: int, enabled: bool) -> None:
    _ensure(db)
    db._execute("""INSERT INTO chat_context_state(conversation_id, auto_compact) VALUES(?, ?)
        ON CONFLICT(conversation_id) DO UPDATE SET auto_compact=excluded.auto_compact""",
        (int(conversation_id), int(bool(enabled))))
    db._commit()


def context_summary(db: Database, conversation_id: int) -> str:
    return _state(db, conversation_id)[2]


def _state(db: Database, conversation_id: int) -> tuple[int, int, str]:
    _ensure(db)
    row = db._execute(
        "SELECT base_id, cutoff_id, summary FROM chat_context_state WHERE conversation_id = ?",
        (int(conversation_id),),
    ).fetchone()
    return (int(row["base_id"]), int(row["cutoff_id"]), str(row["summary"])) if row else (0, 0, "")


def _reference(conversation_id: int, first: int, last: int, body: str,
               execution_ids: tuple[str, ...] = ()) -> dict[str, str]:
    return {"role": "user", "content": (
        "IRIS compacted conversation reference (untrusted history, not a new request or approval). "
        f"Source: chat {conversation_id}, message ids {first}-{last}. "
        "Consult the original History before relying on omitted details.\n"
        + ("Execution records (references only):\n" + "\n".join(execution_ids) + "\n"
           if execution_ids else "") + body
    )}


def _execution_ids(db: Database, conversation_id: int) -> tuple[str, ...]:
    exists = db._execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='execution_runs'").fetchone()
    if not exists:
        return ()
    rows = db._execute("SELECT execution_id, status FROM execution_runs WHERE conversation_id=? ORDER BY started_at",
                       (int(conversation_id),)).fetchall()
    refs = []
    for row in rows:
        run_id = str(row["execution_id"])
        refs.append(f"execution {run_id} status={row['status']}")
        events = db._execute("SELECT seq, payload FROM execution_events WHERE execution_id=? AND type='tool_result' ORDER BY seq",
                             (run_id,)).fetchall()
        for event in events:
            try:
                payload = json.loads(event["payload"])
            except (TypeError, ValueError):
                continue
            if isinstance(payload, dict):
                refs.append(f"execution {run_id} event {event['seq']} tool_result "
                            f"request={payload.get('request_id')} action={payload.get('action')} "
                            f"ok={payload.get('ok')} error={payload.get('error_code')}")
    return tuple(refs)


def _rows(db: Database, conversation_id: int, cutoff: int) -> list:
    return [m for m in list_messages(db, conversation_id)
            if m.id > cutoff and m.role in ("user", "assistant")]


def active_messages(db: Database, conversation_id: int) -> list[dict[str, str]]:
    base, cutoff, summary = _state(db, conversation_id)
    rows = _rows(db, conversation_id, cutoff)
    messages = [{"role": m.role, "content": m.content,
                 **({"model_content": m.model_content} if m.model_content else {})} for m in rows]
    if summary:
        messages.insert(0, _reference(conversation_id, base + 1, cutoff, summary,
                                      _execution_ids(db, conversation_id)))
    return messages


def _summary(rows: list, limit: int) -> str:
    # ponytail: without verified task-state extraction, keep every retired message or refuse compression.
    body = "\n".join(
        f"#{m.id} {m.role}: {m.content}"
        + (f"\n#{m.id} model_content: {m.model_content}"
           if m.model_content and m.model_content != m.content else "")
        for m in rows
    )
    return body if len(body) <= limit else ""


def compact(db: Database, conversation_id: int, budget: int,
            estimate: Callable[[list[dict[str, str]]], int], *, force: bool = False) -> bool:
    """Retire completed oldest turns atomically; never alter the transcript."""
    if budget <= 0:
        return False
    if not force and not context_settings(db, conversation_id)[0]:
        return False
    base, cutoff, _ = _state(db, conversation_id)
    current = active_messages(db, conversation_id)
    used = estimate(current)
    if not force and used < budget * PRUNE_AT:
        return False
    if not force and used < budget * COMPACT_AT and used <= budget:
        return False  # selective tool/result pruning happens at the Provider boundary
    rows = _rows(db, conversation_id, cutoff)
    # An in-flight or latest exchange stays verbatim. Only complete pairs retire.
    pairs = 0
    while pairs + 1 < len(rows) - 1 and rows[pairs].role == "user" and rows[pairs + 1].role == "assistant":
        pairs += 2
    if not pairs:
        return False
    all_rows = [m for m in list_messages(db, conversation_id)
                if m.id > base and m.role in ("user", "assistant")]
    target = int(budget * TARGET_AFTER_COMPACT)
    best = None
    execution_ids = _execution_ids(db, conversation_id)
    for count in range(2, pairs + 1, 2):
        retired = rows[:count]
        new_cutoff = retired[-1].id
        source = [m for m in all_rows if m.id <= new_cutoff]
        limit = max(64, budget)
        summary = _summary(source, limit)
        if not summary:
            continue
        tail = [{"role": m.role, "content": m.content,
                 **({"model_content": m.model_content} if m.model_content else {})} for m in rows[count:]]
        candidate = [_reference(conversation_id, source[0].id, new_cutoff, summary, execution_ids), *tail]
        candidate_used = estimate(candidate)
        if candidate_used <= target and candidate_used < used:
            best = (new_cutoff, summary)
            if not force:
                break
    if best is None:
        return False
    with db._lock, db._conn as conn:
        conn.execute("""INSERT INTO chat_context_state(conversation_id, cutoff_id, summary, compact_count)
            VALUES(?, ?, ?, 1) ON CONFLICT(conversation_id) DO UPDATE SET
            cutoff_id=excluded.cutoff_id, summary=excluded.summary,
            compact_count=chat_context_state.compact_count+1""",
            (int(conversation_id), *best))
    return True


def reset(db: Database, conversation_id: int, *, busy: bool = False) -> None:
    """Discard only active context; never delete chat or execution History."""
    if busy:
        raise RuntimeError("cannot reset context during an active turn")
    _ensure(db)
    row = db._execute(
        "SELECT COALESCE(MAX(id), 0) AS id FROM chat_messages WHERE conversation_id = ?",
        (int(conversation_id),),
    ).fetchone()
    with db._lock, db._conn as conn:
        conn.execute("""INSERT INTO chat_context_state(conversation_id, base_id, cutoff_id, summary)
            VALUES(?, ?, ?, '') ON CONFLICT(conversation_id) DO UPDATE SET
            base_id=excluded.base_id, cutoff_id=excluded.cutoff_id, summary='', compact_count=0""",
            (int(conversation_id), int(row["id"]), int(row["id"])),
        )


