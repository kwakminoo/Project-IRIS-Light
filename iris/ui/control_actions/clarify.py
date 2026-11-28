"""Native clarify.manage — GUI answers mint tickets; model calls only claim them."""

from __future__ import annotations

from typing import Any

from iris.runtime.clarify_host import (
    clarify_permission_fingerprint,
    clear_clarify_pending,
    mark_clarify_pending,
    session_clarify_store,
)
from iris.runtime.clarify_wait import ClarifySnapshot, ResumeTicket
from iris.system.control_surface import ActionRegistry, err_result, ok_result
from iris.system.execution_context import host_execution_context, strip_trust_fields


def _trusted_store():
    context = host_execution_context()
    if context is None:
        raise ValueError("clarify.manage requires a trusted host turn")
    sid = context.effective_session_id()
    if not sid:
        raise ValueError("clarify.manage requires session scope")
    return session_clarify_store(sid), context


def _snap_payload(snap: ClarifySnapshot, *, state: str) -> dict[str, Any]:
    return {
        "state": state,
        "question_id": snap.question_id,
        "question_text": snap.question_text,
        "original_goal": snap.original_goal,
        "progress_note": snap.progress_note,
        "created_at": snap.created_at,
        "expires_at": snap.expires_at,
        "session_id": snap.session_id,
        "turn_id": snap.turn_id,
    }


def _ticket_payload(ticket: ResumeTicket) -> dict[str, Any]:
    return {
        "question_id": ticket.question_id,
        "answer": ticket.answer,
        "snapshot_hash": ticket.snapshot_hash,
    }


def register_clarify_actions(registry: ActionRegistry) -> None:
    def manage(args: dict[str, Any]) -> dict[str, Any]:
        raw = strip_trust_fields(args if isinstance(args, dict) else {})
        op = str(raw.get("operation") or raw.get("action") or "").strip().lower()
        try:
            store, context = _trusted_store()
        except ValueError as exc:
            return err_result("clarify.manage", str(exc))

        try:
            if op == "open":
                qid = str(raw.get("question_id") or "").strip()
                text = str(raw.get("question_text") or "").strip()
                if not qid or not text:
                    return err_result(
                        "clarify.manage",
                        "open requires question_id and question_text",
                    )
                snap = store.open(
                    qid,
                    text,
                    original_goal=str(raw.get("original_goal") or ""),
                    progress_note=str(raw.get("progress_note") or ""),
                    permission_fingerprint=clarify_permission_fingerprint(context),
                    ttl_seconds=300.0,
                    turn_id=str(context.turn_id or ""),
                    principal=context.principal,
                )
                mark_clarify_pending(store.session_id, qid)
                return ok_result(
                    "clarify.manage",
                    _snap_payload(snap, state="awaiting"),
                )

            if op == "resume":
                qid = str(raw.get("question_id") or "").strip()
                if not qid or any(key in raw for key in ("user_answer", "answer", "permission_fingerprint")):
                    return err_result("clarify.manage", "resume requires question_id and a GUI answer ticket")
                ticket = store.consume_ticket(
                    qid, principal=context.principal,
                    revalidate_permissions=lambda: clarify_permission_fingerprint(context),
                )
                clear_clarify_pending(store.session_id)
                return ok_result("clarify.manage", _ticket_payload(ticket))

            if op == "cancel":
                if store.snapshot is None or store.snapshot.principal != context.principal:
                    return err_result("clarify.manage", "principal mismatch")
                if store.state == "resumed" and store.reject_pending_ticket():
                    snap = store.snapshot
                else:
                    snap = store.cancel()
                clear_clarify_pending(store.session_id)
                return ok_result(
                    "clarify.manage",
                    _snap_payload(snap, state="cancelled"),
                )

            if op == "expire":
                if store.snapshot is None or store.snapshot.principal != context.principal:
                    return err_result("clarify.manage", "principal mismatch")
                snap = store.expire()
                clear_clarify_pending(store.session_id)
                return ok_result(
                    "clarify.manage",
                    _snap_payload(snap, state="expired"),
                )

            return err_result(
                "clarify.manage",
                f"unknown operation: {op or '(empty)'}",
            )
        except ValueError as exc:
            return err_result("clarify.manage", str(exc))

    registry.register(
        "clarify.manage",
        manage,
        summary=(
            "Clarify await/resume (open|resume|cancel|expire). "
            "Open asks a question. GUI input auto-resumes with a one-use host ticket."
        ),
        risk="low",
        confirm_required=False,
    )
