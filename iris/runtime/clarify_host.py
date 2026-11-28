"""Host helpers for ClarifyWait Speak/Control wire (FFC-03 Unit 4c).

Session-scoped store registry. One clarify wait per conversation/session.
"""

from __future__ import annotations

import threading
import hashlib

from iris.runtime.clarify_wait import ClarifyWaitStore
from iris.storage.database import Database
from iris.system.execution_context import ExecutionContext

_lock = threading.RLock()
_stores: dict[str, ClarifyWaitStore] = {}
_persistence_db: Database | None = None
_restart_cancelled: set[str] = set()
_PENDING_KEY = "clarify_wait_pending_v1:"


def bind_clarify_persistence(db: Database) -> None:
    """On launch, invalidate waits lost with the prior process; never restore a ticket."""
    global _persistence_db
    with _lock:
        if _persistence_db is db:
            return
        _stores.clear()
        _restart_cancelled.clear()
        _persistence_db = db
        rows = db._execute(
            "SELECT key FROM user_preferences WHERE key LIKE ? AND value != ''",
            (_PENDING_KEY + "%",),
        ).fetchall()
        for row in rows:
            sid = str(row["key"])[len(_PENDING_KEY):]
            _restart_cancelled.add(sid)
            db.set_preference(_PENDING_KEY + sid, "")


def unbind_clarify_persistence(db: Database) -> None:
    global _persistence_db
    with _lock:
        if _persistence_db is db:
            _persistence_db = None


def mark_clarify_pending(session_id: str, question_id: str) -> None:
    with _lock:
        _restart_cancelled.discard(session_id)
        if _persistence_db is not None:
            _persistence_db.set_preference(_PENDING_KEY + session_id, question_id)


def clear_clarify_pending(session_id: str) -> None:
    with _lock:
        if _persistence_db is not None:
            _persistence_db.set_preference(_PENDING_KEY + session_id, "")


def reject_pending_clarify_ticket(session_id: str) -> bool:
    with _lock:
        store = _stores.get(str(session_id or "").strip())
        rejected = bool(store and store.reject_pending_ticket())
        if rejected:
            clear_clarify_pending(store.session_id)
        return rejected


def cancel_session_clarify(session_id: str) -> bool:
    with _lock:
        store = _stores.get(str(session_id or "").strip())
        if store is None:
            return False
        if store.state == "awaiting":
            store.cancel()
            clear_clarify_pending(store.session_id)
            return True
        store.finish_continuation()
        return reject_pending_clarify_ticket(store.session_id)


def finish_session_clarify_continuation(session_id: str) -> None:
    with _lock:
        store = _stores.get(str(session_id or "").strip())
        if store is not None:
            store.finish_continuation()


def clarify_permission_fingerprint(context: ExecutionContext) -> str:
    """Bind a wait to the host's current principal, session and workspace authority."""
    parts = (
        context.effective_session_id(), context.principal, context.permission_scope,
        context.workspace_id, context.workspace_root,
    )
    if not parts[0] or not parts[1]:
        raise ValueError("trusted session and principal required")
    return hashlib.sha256("\0".join(parts).encode("utf-8")).hexdigest()


def deliver_gui_clarify_answer(context: ExecutionContext, answer: str):
    """Only the GUI submit path may turn a user's text into a pending ticket."""
    sid = context.effective_session_id()
    fingerprint = clarify_permission_fingerprint(context)
    with _lock:
        store = _stores.get(sid)
        if sid in _restart_cancelled and (store is None or store.state == "idle"):
            _restart_cancelled.remove(sid)
            raise ValueError("clarification was cancelled after restart; ask again")
        if store is None or store.state != "awaiting" or store.snapshot is None:
            return None
        return store.resume(
            store.snapshot.question_id, answer, principal=context.principal,
            revalidate_permissions=lambda: fingerprint,
        )


def consume_gui_clarify_ticket(context: ExecutionContext, question_id: str):
    """Claim the GUI answer before launching its continuation turn."""
    sid = context.effective_session_id()
    fingerprint = clarify_permission_fingerprint(context)
    with _lock:
        store = _stores.get(sid)
        if store is None or store.snapshot is None:
            raise ValueError("no GUI answer ticket")
        ticket = store.consume_ticket(
            question_id, principal=context.principal,
            revalidate_permissions=lambda: fingerprint,
        )
        clear_clarify_pending(sid)
        return ticket, store.snapshot


def session_clarify_store(session_id: str) -> ClarifyWaitStore:
    """In-process ClarifyWaitStore keyed by conversation/session id."""
    sid = str(session_id or "").strip()
    if not sid:
        raise ValueError("session_id required")
    with _lock:
        store = _stores.get(sid)
        if store is not None:
            return store
        store = ClarifyWaitStore(sid)
        _stores[sid] = store
        return store


def drop_session_clarify_store(session_id: str) -> None:
    """Test/teardown helper — remove one session store from the registry."""
    sid = str(session_id or "").strip()
    if not sid:
        return
    with _lock:
        _stores.pop(sid, None)
