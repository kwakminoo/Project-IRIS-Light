"""Host helpers for TurnTodo Speak/Control wire (FFC-03 Unit 4b).

Session-scoped store registry + mint helpers. Model never mints tokens.
"""

from __future__ import annotations

import threading
from pathlib import Path

from iris.runtime.todo_evidence_ledger import HostEvidenceLedger
from iris.runtime.turn_todo import TodoEvidence, TurnTodoStore

_lock = threading.RLock()
_stores: dict[str, TurnTodoStore] = {}


def mint_tool_result(
    ledger: HostEvidenceLedger,
    *,
    call_id_or_run_id: str,
    tool_name: str,
    ok: bool,
    session_id: str = "",
    item_id: str = "",
    turn_id: str = "",
) -> TodoEvidence | None:
    """Host-only proof that a tool call finished (kind=tool_result)."""
    if not ok:
        return None
    call = str(call_id_or_run_id or "").strip() or "unknown"
    name = str(tool_name or "").strip() or "tool"
    return ledger.mint("tool_result", f"{name} ok call={call}", session_id=session_id,
                       item_id=item_id, turn_id=turn_id, action=name if item_id else "")


def evidence_for_host_tool_result(session_id: str, *, turn_id: str, call_id: str, action: str) -> dict[str, str] | None:
    """Only an unambiguous active item receives proof for a verified host success."""
    sid = str(session_id or "").strip()
    if not sid or not call_id or action in {"todo.manage", "clarify.manage", "delegate.manage"}:
        return None
    store = session_todo_store(sid, persist=True)
    active = [row for row in store.active() if row.status == "in_progress"]
    if len(active) != 1 or active[0].expected_action != action:
        return None
    item = active[0]
    proof = mint_tool_result(store.ledger, call_id_or_run_id=call_id, tool_name=action,
                             ok=True, session_id=sid, item_id=item.id, turn_id=turn_id)
    return {"item_id": item.id, "token": proof.token} if proof else None


def session_todo_store(
    session_id: str,
    *,
    persist_dir: Path | str | None = None,
    persist: bool = False,
) -> TurnTodoStore:
    """In-process TurnTodoStore keyed by conversation/session id."""
    sid = str(session_id or "").strip()
    if not sid:
        raise ValueError("session_id required")
    with _lock:
        store = _stores.get(sid)
        if store is not None:
            return store
        root = persist_dir if persist_dir is not None else (Path.home() / ".iris-light" / "todos" if persist else None)
        store = (TurnTodoStore.load(sid, persist_dir=root, ledger=HostEvidenceLedger())
                 if root is not None else TurnTodoStore(sid, ledger=HostEvidenceLedger()))
        _stores[sid] = store
        return store


def cancel_session_todos(session_id: str) -> None:
    sid = str(session_id or "").strip()
    if sid:
        session_todo_store(sid, persist=True).cancel_active()


def drop_session_todo_store(session_id: str) -> None:
    """Test/teardown helper — remove one session store from the registry."""
    sid = str(session_id or "").strip()
    if not sid:
        return
    with _lock:
        _stores.pop(sid, None)
