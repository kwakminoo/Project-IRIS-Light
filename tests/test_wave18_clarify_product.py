from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock, patch

from iris.runtime.clarify_host import (
    bind_clarify_persistence,
    cancel_session_clarify,
    clarify_permission_fingerprint,
    consume_gui_clarify_ticket,
    deliver_gui_clarify_answer,
    drop_session_clarify_store,
    reject_pending_clarify_ticket,
    session_clarify_store,
    unbind_clarify_persistence,
)
from iris.runtime.clarify_wait import ClarifyWaitStore
from iris.storage.database import Database
from iris.system.control_surface import ActionRegistry
from iris.system.execution_context import bind_host_tool_call_meta, make_execution_context
from iris.ui.control_actions.clarify import register_clarify_actions
from iris.ui.window.main_window import MainWindow


def _context(session: str, principal: str = "iris.desktop"):
    return make_execution_context(
        session_id=session, conversation_id=session, turn_id="turn-1",
        principal=principal, source="desktop", surface="control",
    )


def test_model_cannot_forge_answer_and_gui_ticket_is_one_use():
    sid = "wave18-clarify-one-use"
    drop_session_clarify_store(sid)
    registry = ActionRegistry()
    register_clarify_actions(registry)
    context = replace(_context(sid), surface="home")
    try:
        with bind_host_tool_call_meta(execution_context=context):
            opened = registry.invoke("clarify.manage", {
                "operation": "open", "question_id": "q1", "question_text": "Which folder?",
                "permission_fingerprint": "model-chosen", "ttl_seconds": 1,
            })
            assert opened["ok"] and opened["result"]["state"] == "awaiting"
            assert opened["result"]["expires_at"] - opened["result"]["created_at"] == 300
            forged = registry.invoke("clarify.manage", {
                "operation": "resume", "question_id": "q1", "user_answer": "forged",
                "permission_fingerprint": "model-chosen",
            })
            assert not forged["ok"]
        try:
            deliver_gui_clarify_answer(replace(context, principal="other"), "C:/wrong")
            raise AssertionError("wrong principal must not answer")
        except ValueError:
            pass
        ticket = deliver_gui_clarify_answer(replace(context, surface="control"), "C:/work")
        assert ticket is not None and ticket.answer == "C:/work"
        with bind_host_tool_call_meta(execution_context=context):
            repeated_open = registry.invoke("clarify.manage", {
                "operation": "open", "question_id": "q2", "question_text": "Repeat?",
            })
            assert not repeated_open["ok"] and "resume" in repeated_open["error"]
            resumed = registry.invoke("clarify.manage", {
                "operation": "resume", "question_id": "q1",
            })
            assert resumed["ok"] and resumed["result"]["answer"] == "C:/work"
            assert not registry.invoke("clarify.manage", {
                "operation": "resume", "question_id": "q1",
            })["ok"]
            duplicate = registry.invoke("clarify.manage", {
                "operation": "open", "question_id": "q1", "question_text": "Which folder?",
            })
            assert not duplicate["ok"] and "already answered" in duplicate["error"]
            duplicate_new_id = registry.invoke("clarify.manage", {
                "operation": "open", "question_id": "q-next", "question_text": "Which folder?",
            })
            assert not duplicate_new_id["ok"] and "already answered" in duplicate_new_id["error"]
            assert session_clarify_store(sid)._ticket_used
            session_clarify_store(sid).finish_continuation()
            later_request = registry.invoke("clarify.manage", {
                "operation": "open", "question_id": "q-later", "question_text": "Which folder?",
            })
            assert later_request["ok"]
    finally:
        drop_session_clarify_store(sid)


def test_cancel_restart_and_expiry_reject_a_pending_answer(tmp_path):
    sid = "wave18-clarify-limits"
    drop_session_clarify_store(sid)
    db = Database(tmp_path / "clarify.db")
    bind_clarify_persistence(db)
    registry = ActionRegistry()
    register_clarify_actions(registry)
    context = _context(sid)
    try:
        with bind_host_tool_call_meta(execution_context=context):
            assert registry.invoke("clarify.manage", {
                "operation": "open", "question_id": "q2", "question_text": "Continue?",
            })["ok"]
            assert registry.invoke("clarify.manage", {"operation": "cancel"})["ok"]
        assert deliver_gui_clarify_answer(context, "yes") is None
        with bind_host_tool_call_meta(execution_context=context):
            assert registry.invoke("clarify.manage", {
                "operation": "open", "question_id": "q3", "question_text": "Still?",
            })["ok"]
        assert db.get_preference("clarify_wait_pending_v1:" + sid) == "q3"
        unbind_clarify_persistence(db)
        bind_clarify_persistence(db)  # a new process invalidates the old wait
        with bind_host_tool_call_meta(execution_context=context):
            assert not registry.invoke("clarify.manage", {
                "operation": "resume", "question_id": "q3",
            })["ok"]
        try:
            deliver_gui_clarify_answer(context, "old answer")
            raise AssertionError("old answer after restart must be rejected")
        except ValueError as exc:
            assert "restart" in str(exc)
    finally:
        drop_session_clarify_store(sid)
        unbind_clarify_persistence(db)
        db.close()

    store = ClarifyWaitStore("wave18-expired")
    store.open("q4", "Expired?", principal="iris.desktop", now=1.0, ttl_seconds=1.0)
    try:
        store.resume("q4", "yes", principal="iris.desktop", revalidate_permissions=lambda: "", now=2.0)
        raise AssertionError("expired clarify must not resume")
    except ValueError:
        pass


def test_gui_send_mints_ticket_before_dispatch_and_rejects_changed_authority():
    sid = "20262"
    drop_session_clarify_store(sid)
    context = _context(sid)
    store = session_clarify_store(sid)
    store.open("q5", "Which folder?", principal=context.principal,
               permission_fingerprint=clarify_permission_fingerprint(context))
    dispatcher = SimpleNamespace(submit=Mock())
    chat = SimpleNamespace(append_message_instant=Mock())
    window = SimpleNamespace(
        _conversation_id=int(sid), _pending_clarify_resume={}, _turn_dispatcher=dispatcher,
        _chat=chat, _try_open_at_path_refs=lambda _text: None,
        _log_user_input=lambda _text: None,
        _format_user_turn_content=lambda turn: turn.text,
    )
    try:
        with patch("iris.ui.control_bindings.capture_execution_context",
                   return_value=replace(context, principal="iris.control", workspace_root="changed")):
            MainWindow._on_user_text(window, "C:/wrong")
        dispatcher.submit.assert_not_called()
        assert store.state == "cancelled"
        with patch("iris.ui.control_bindings.capture_execution_context",
                   return_value=replace(context, principal="iris.control")):
            MainWindow._on_user_text(window, "ordinary new request")
        assert dispatcher.submit.call_args.kwargs["text"] == "ordinary new request"
        store.open("q5", "Which folder?", principal=context.principal,
                   permission_fingerprint=clarify_permission_fingerprint(context))
        with patch("iris.ui.control_bindings.capture_execution_context",
                   return_value=replace(context, principal="iris.control")):
            MainWindow._on_user_text(window, "C:/work")
        assert store.state == "resumed"
        assert window._pending_clarify_resume[int(sid)] == "q5"
        assert dispatcher.submit.call_args.kwargs["text"] == "C:/work"
    finally:
        drop_session_clarify_store(sid)


def test_gui_explicit_refusal_cancels_only_an_awaiting_question():
    sid = "20264"
    drop_session_clarify_store(sid)
    context = _context(sid)
    store = session_clarify_store(sid)
    store.open("q8", "Proceed?", principal=context.principal,
               permission_fingerprint=clarify_permission_fingerprint(context))
    dispatcher = SimpleNamespace(submit=Mock())
    chat = SimpleNamespace(append_message_instant=Mock())
    window = SimpleNamespace(
        _conversation_id=int(sid), _pending_clarify_resume={}, _turn_dispatcher=dispatcher,
        _chat=chat, _try_open_at_path_refs=lambda _text: None,
        _log_user_input=lambda _text: None,
        _format_user_turn_content=lambda turn: turn.text,
    )
    try:
        MainWindow._on_user_text(window, "/cancel")
        assert store.state == "cancelled"
        dispatcher.submit.assert_not_called()
        with patch("iris.ui.control_bindings.capture_execution_context",
                   return_value=replace(context, principal="iris.control")):
            MainWindow._on_user_text(window, "ordinary new request")
        assert dispatcher.submit.call_args.kwargs["text"] == "ordinary new request"
    finally:
        drop_session_clarify_store(sid)


def test_host_auto_claims_gui_ticket_once_for_same_authority():
    sid = "20265"
    drop_session_clarify_store(sid)
    context = _context(sid)
    store = session_clarify_store(sid)
    store.open("q9", "Which value?", original_goal="finish task", progress_note="waiting",
               principal=context.principal,
               permission_fingerprint=clarify_permission_fingerprint(context))
    try:
        deliver_gui_clarify_answer(context, "answer")
        try:
            consume_gui_clarify_ticket(replace(context, workspace_root="other"), "q9")
            raise AssertionError("foreign workspace cannot claim")
        except ValueError:
            pass
        ticket, snap = consume_gui_clarify_ticket(context, "q9")
        assert ticket.answer == "answer" and snap.original_goal == "finish task"
        assert snap.progress_note == "waiting" and store._ticket_used
        try:
            consume_gui_clarify_ticket(context, "q9")
            raise AssertionError("ticket cannot be reused")
        except ValueError:
            pass
    finally:
        drop_session_clarify_store(sid)


def test_completed_continuation_allows_same_question_in_a_later_turn():
    sid = "20266"
    drop_session_clarify_store(sid)
    context = _context(sid)
    store = session_clarify_store(sid)
    store.open("q10", "Which value?", principal=context.principal,
               permission_fingerprint=clarify_permission_fingerprint(context))
    deliver_gui_clarify_answer(context, "answer")
    consume_gui_clarify_ticket(context, "q10")
    try:
        try:
            store.open("q11", "Which value?", principal=context.principal)
            raise AssertionError("duplicate question during continuation must fail")
        except ValueError:
            pass
        slot = SimpleNamespace(conversation_id=int(sid))
        window = SimpleNamespace(
            _runs=SimpleNamespace(owning=lambda _id: slot), _conversation_id=int(sid),
            _watch_turn_land=lambda _message: None, _turn_worker_meta={},
            _land_assistant_db=Mock(), _relay_foreground_turn=Mock(),
        )
        with patch("iris.ui.window.main_window.clear_turn_execution_context"):
            MainWindow._on_chat_finished_for_turn(window, "done", "turn-id")
        assert window._land_assistant_db.called
        assert store.open("q12", "Which value?", principal=context.principal).question_id == "q12"
    finally:
        drop_session_clarify_store(sid)


def test_unclaimed_gui_ticket_is_rejected_on_turn_failure_or_finish():
    sid = "20263"
    drop_session_clarify_store(sid)
    context = _context(sid)
    store = session_clarify_store(sid)
    store.open("q6", "Which value?", principal=context.principal,
               permission_fingerprint=clarify_permission_fingerprint(context))
    deliver_gui_clarify_answer(context, "answer")
    slot = SimpleNamespace(conversation_id=int(sid))
    window = SimpleNamespace(
        _runs=SimpleNamespace(owning=lambda _id: slot), _conversation_id=int(sid),
        _pending_clarify_resume={int(sid): "q6"},
        _land_failed_turn=Mock(), _relay_foreground_turn=Mock(),
    )
    try:
        MainWindow._on_chat_failed_for_turn(window, "failure", "turn-id")
        assert store.state == "cancelled" and store._ticket_used
        assert not window._pending_clarify_resume
        assert window._land_failed_turn.called
        store.open("q7", "Which value?", principal=context.principal,
                   permission_fingerprint=clarify_permission_fingerprint(context))
        deliver_gui_clarify_answer(context, "answer")
        landed = []
        window._watch_turn_land = lambda _message: None
        window._turn_worker_meta = {}
        window._turn_execution_meta = {}
        window._land_assistant_db = lambda _tid, body, **_kw: landed.append(body)
        MainWindow._on_chat_finished_for_turn(window, "model claimed success", "turn-id")
        assert store.state == "cancelled" and store._ticket_used
        assert len(landed) == 1 and "not claimed" in landed[0]
        assert not reject_pending_clarify_ticket(sid)
    finally:
        drop_session_clarify_store(sid)
