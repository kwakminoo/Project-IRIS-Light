"""채팅 세션·마이크·활동 로그 컨트롤 액션."""

from __future__ import annotations

from typing import Any

from iris.system.control_surface import (
    ActionRegistry,
)
from iris.ui.control_actions.hosts import ChatHost

def register_chat_actions(window: ChatHost, reg: ActionRegistry) -> None:
    from iris.ui.control_bindings import (
        _log,
        err_result,
        ok_result,
    )

    def chat_set_model(args: dict[str, Any]) -> dict[str, Any]:
        return err_result("chat.set_model", "Choose a model directly in the model picker UI")

    def chat_clear_history(_a: dict[str, Any]) -> dict[str, Any]:
        window.reset_current_conversation()
        _log(window, "chat.clear_history", True)
        return ok_result(
            "chat.clear_history",
            {"history_len": 0, "conversation_id": window._conversation_id},
        )

    def chat_new_session(_a: dict[str, Any]) -> dict[str, Any]:
        window._on_new_chat_requested()
        _log(window, "chat.new_session", True)
        return ok_result(
            "chat.new_session",
            {"conversation_id": window._conversation_id},
        )

    def chat_list_sessions(args: dict[str, Any]) -> dict[str, Any]:
        from iris.storage.conversations import list_conversations

        try:
            limit = int(args.get("limit") or 20)
        except (TypeError, ValueError):
            limit = 20
        items = list_conversations(
            window._db,
            limit=max(1, min(limit, 100)),
            include_empty_id=window._conversation_id,
        )
        return ok_result(
            "chat.list_sessions",
            {
                "active_id": window._conversation_id,
                "sessions": [
                    {
                        "id": c.id,
                        "title": c.title,
                        "message_count": c.message_count,
                        "updated_at": c.updated_at,
                    }
                    for c in items
                ],
            },
        )

    def chat_open_session(args: dict[str, Any]) -> dict[str, Any]:
        from iris.storage.conversations import get_conversation

        raw = args.get("id") if args.get("id") is not None else args.get("conversation_id")
        try:
            cid = int(raw)
        except (TypeError, ValueError):
            return err_result("chat.open_session", "id required")
        if get_conversation(window._db, cid) is None:
            return err_result("chat.open_session", f"conversation {cid} not found")
        window._on_conversation_selected(cid)
        _log(window, "chat.open_session", True)
        return ok_result("chat.open_session", {"conversation_id": cid})

    def chat_stop(_a: dict[str, Any]) -> dict[str, Any]:
        window._on_chat_stop()
        _log(window, "chat.stop", True)
        return ok_result("chat.stop", {})

    def chat_send(args: dict[str, Any]) -> dict[str, Any]:
        text = str(args.get("text") or args.get("message") or "").strip()
        if not text:
            return err_result("chat.send", "text required")
        window._on_user_text(text)
        _log(window, "chat.send", True)
        return ok_result("chat.send", {"queued": True, "chars": len(text)})

    def voice_toggle_mic(_a: dict[str, Any]) -> dict[str, Any]:
        window._on_chat_mic_clicked()
        mic = getattr(window, "_mic", None)
        state = getattr(getattr(mic, "state", None), "value", str(getattr(mic, "state", "")))
        _log(window, "voice.toggle_mic", True)
        return ok_result("voice.toggle_mic", {"mic_state": state})

    def voice_mic_off(_a: dict[str, Any]) -> dict[str, Any]:
        window._set_mic_listen(False)
        mic = getattr(window, "_mic", None)
        state = getattr(getattr(mic, "state", None), "value", str(getattr(mic, "state", "")))
        _log(window, "voice.mic_off", True)
        return ok_result("voice.mic_off", {"mic_state": state, "listening": False})

    def voice_mic_on(_a: dict[str, Any]) -> dict[str, Any]:
        window._set_mic_listen(True)
        mic = getattr(window, "_mic", None)
        state = getattr(getattr(mic, "state", None), "value", str(getattr(mic, "state", "")))
        _log(window, "voice.mic_on", True)
        return ok_result("voice.mic_on", {"mic_state": state})

    def voice_mic_status(_a: dict[str, Any]) -> dict[str, Any]:
        from iris.audio.microphone_controller import MicState

        mic = getattr(window, "_mic", None)
        state = getattr(getattr(mic, "state", None), "value", str(getattr(mic, "state", "")))
        listening = bool(
            mic is not None and getattr(mic, "state", None) not in (MicState.OFF, MicState.ERROR)
        )
        return ok_result(
            "voice.mic_status",
            {
                "mic_state": state,
                "listening": listening,
                "stt_enabled": bool(getattr(window._voice_prefs, "stt_enabled", False)),
                "preferred": bool(
                    getattr(window._voice_prefs, "mic_listen_preferred", False)
                ),
            },
        )

    def call_control(args: dict[str, Any]) -> dict[str, Any]:
        from iris.runtime.voice_intents import VoiceIntent

        operation = args.get("operation")
        monitor = getattr(window, "_call_monitor", None)
        intents = {"answer": VoiceIntent.ANSWER_CALL, "reject": VoiceIntent.REJECT_CALL,
                   "hang_up": VoiceIntent.HANG_UP}
        if operation not in intents or monitor is None:
            return err_result("call.control", "Invalid operation or call monitor unavailable")
        ready = monitor.is_in_call() if operation == "hang_up" else monitor.is_ringing()
        if not ready:
            return err_result("call.control", "Operation unavailable in current call state")
        if not window._run_voice_intent(intents[operation], source="tool"):
            return err_result("call.control", "Call operation failed")
        return ok_result("call.control", {"operation": operation})

    def alert_control(args: dict[str, Any]) -> dict[str, Any]:
        from iris.runtime.voice_intents import VoiceIntent

        intents = {"read": VoiceIntent.READ_ALERT, "repeat": VoiceIntent.REPEAT_ALERT,
                   "silence": VoiceIntent.SILENCE_ALERT}
        operation = args.get("operation")
        if operation not in intents:
            return err_result("alert.control", "Invalid operation")
        if not window._run_voice_intent(intents[operation], source="tool"):
            return err_result("alert.control", "Alert operation unavailable")
        return ok_result("alert.control", {"operation": operation})

    def monitor_status(_args: dict[str, Any]) -> dict[str, Any]:
        monitor = getattr(window, "_pinned_monitor", None)
        return ok_result("monitor.status", {"available": monitor is not None,
                         "lines": monitor.status_lines() if monitor is not None else []})

    def monitor_refresh(_args: dict[str, Any]) -> dict[str, Any]:
        monitor = getattr(window, "_pinned_monitor", None)
        if monitor is None:
            return err_result("monitor.refresh", "Pinned monitor unavailable")
        monitor.analyze_soon()
        return ok_result("monitor.refresh", {"queued": True})

    reg.register("call.control", call_control, summary="Answer, reject or hang up a call",
                 risk="high", confirm_required=True)
    reg.register("alert.control", alert_control, summary="Read, repeat or silence an alert")
    reg.register("monitor.status", monitor_status, summary="Read cached pinned window status")
    reg.register("monitor.refresh", monitor_refresh, summary="Request pinned window analysis")

    def activity_log(args: dict[str, Any]) -> dict[str, Any]:
        text = str(args.get("text") or args.get("message") or "").strip()
        if not text:
            return err_result("activity.log", "text required")
        window._live_activity.append_instant_line(text)
        return ok_result("activity.log", {})

    def notify_add(args: dict[str, Any]) -> dict[str, Any]:
        title = str(args.get("title") or "Iris").strip()
        message = str(args.get("message") or args.get("text") or "").strip()
        category = str(args.get("category") or "INFO").strip() or "INFO"
        window._notes.try_add_alert(
            target_id=0,
            category=category,
            title=title,
            message=message,
            focus_hint="",
            event_id=0,
        )
        return ok_result("notify.add_alert", {"title": title})

    reg.register(
        "chat.set_model",
        chat_set_model,
        summary="Select chat/Ollama model and sync Iris Agent",
        risk="medium",
    )

    reg.register(
        "chat.clear_history",
        chat_clear_history,
        summary="Clear the current chat session (context, transcript and stored messages)",
        risk="medium",
        confirm_required=True,
    )

    reg.register(
        "chat.new_session",
        chat_new_session,
        summary="Start a new chat session (same as sidebar CHATS +)",
        risk="low",
    )

    reg.register(
        "chat.list_sessions",
        chat_list_sessions,
        summary="List saved chat sessions (id, title, message_count)",
        risk="low",
    )

    reg.register(
        "chat.open_session",
        chat_open_session,
        summary="Switch to a saved chat session by id (args.id)",
        risk="low",
    )

    reg.register(
        "chat.stop",
        chat_stop,
        summary="Stop current chat turn (same as Stop button)",
        risk="low",
    )

    reg.register(
        "chat.send",
        chat_send,
        summary="Submit composer text as a user turn (same as Send)",
        risk="medium",
    )

    reg.register(
        "voice.toggle_mic",
        voice_toggle_mic,
        summary="Toggle mic listen (same as titlebar mic icon)",
        risk="medium",
    )

    reg.register(
        "voice.mic_off",
        voice_mic_off,
        summary="Turn microphone listen off",
        risk="low",
    )

    reg.register(
        "voice.mic_on",
        voice_mic_on,
        summary="Turn microphone listen on (requires STT enabled)",
        risk="medium",
    )

    reg.register(
        "voice.mic_status",
        voice_mic_status,
        summary="Get mic listen / STT status",
        risk="low",
    )

    def chat_exec_python(args: dict[str, Any]) -> dict[str, Any]:
        from iris.runtime.chat_code_exec import run_chat_python

        code = str(args.get("code") or args.get("source") or "")
        try:
            timeout_s = float(args.get("timeout_s") or args.get("timeout") or 20)
        except (TypeError, ValueError):
            timeout_s = 20.0
        result = run_chat_python(code, timeout_s=timeout_s)
        ok = bool(result.get("ok"))
        _log(window, "chat.exec_python", ok)
        if not ok:
            return err_result(
                "chat.exec_python",
                str(result.get("error") or "exec failed"),
                {
                    "stdout": result.get("stdout") or "",
                    "stderr": result.get("stderr") or "",
                },
            )
        return ok_result(
            "chat.exec_python",
            {
                "stdout": result.get("stdout") or "",
                "stderr": result.get("stderr") or "",
                "png_paths": result.get("png_paths") or [],
                "chat_markdown": result.get("chat_markdown") or "",
            },
        )

    def chat_search_past(args: dict[str, Any]) -> dict[str, Any]:
        scope = args.get('scope', 'past')
        if scope == 'current':
            from iris.runtime.chat_context import query_current
            from iris.system.execution_context import host_execution_context
            context = host_execution_context()
            try:
                if context is None or not context.effective_session_id():
                    raise ValueError('current chat retrieval requires a trusted host session')
                cid = int(context.effective_session_id())
                data = query_current(window._db, cid, query=args.get('query', ''),
                                     **{key: args[key] for key in ('message_id', 'start_line', 'line_count', 'column', 'limit')
                                        if key in args})
                return ok_result('chat.search_past', data)
            except (TypeError, ValueError) as exc:
                return err_result('chat.search_past', str(exc))
        if scope != 'past' or any(key in args for key in ('message_id', 'start_line', 'line_count', 'column')):
            return err_result('chat.search_past', 'message ranges require scope=current')
        from iris.runtime.past_chats import (
            MAX_PAST_HITS,
            SEMANTIC_UNAVAILABLE_MSG,
            format_past_chats_for_prompt,
            past_chat_limit,
            sources_note,
        )
        from iris.ui.workers.past_chats_worker import run_semantic_past_search_off_ui

        query = str(args.get("query") or args.get("q") or "").strip()
        if not query:
            return err_result("chat.search_past", "query required")
        try:
            raw_limit = int(args.get("limit") or MAX_PAST_HITS)
        except (TypeError, ValueError):
            raw_limit = MAX_PAST_HITS
        limit = past_chat_limit(raw_limit)
        settings = window._model_switch.history_settings
        if not settings.enabled or not settings.reference_past_chats:
            return ok_result(
                "chat.search_past",
                {
                    "hits": [],
                    "prompt_block": "",
                    "sources_note": "",
                    "count": 0,
                    "message": "past chat reference is disabled in settings",
                },
            )
        if not settings.embed_enabled:
            return ok_result(
                "chat.search_past",
                {
                    "hits": [],
                    "prompt_block": "",
                    "sources_note": "",
                    "count": 0,
                    "message": SEMANTIC_UNAVAILABLE_MSG,
                },
            )
        cid = int(getattr(window, "_conversation_id", 0) or 0)
        settings_obj = getattr(window, "_settings", None)
        base_url = str(getattr(settings_obj, "ollama_base_url", "") or "").strip()
        if not base_url:
            base_url = "http://127.0.0.1:11434"
        # Embed path only — off UI thread so 1–9s embed does not freeze Qt.
        chats, message = run_semantic_past_search_off_ui(
            window._model_switch,
            base_url,
            query,
            cid,
            limit=limit,
        )
        hits = []
        for chat in chats:
            entry = chat.entry
            body = (entry.body or "").strip()
            excerpt = body if len(body) <= 240 else body[:240] + "…"
            day = ""
            if entry.created_at:
                day = entry.created_at[:10]
            hits.append(
                {
                    "id": int(entry.id),
                    "conversation_id": int(entry.conversation_id),
                    "day": day,
                    "role": entry.role,
                    "title": entry.title or "",
                    "body": excerpt,
                    "excerpt": excerpt,
                    "similarity": chat.similarity,
                }
            )
        prompt_block = format_past_chats_for_prompt(chats)
        note = sources_note(chats)
        _log(window, "chat.search_past", True)
        payload: dict[str, Any] = {
            "hits": hits,
            "prompt_block": prompt_block,
            "sources_note": note,
            "count": len(hits),
        }
        if message:
            payload["message"] = message
        return ok_result("chat.search_past", payload)

    reg.register("activity.log", activity_log, summary="Append Live Activity line")

    reg.register("notify.add_alert", notify_add, summary="Add notification alert row")

    reg.register(
        "chat.exec_python",
        chat_exec_python,
        summary="Run whitelisted Python (numpy/matplotlib) and return plot PNGs for chat",
        risk="medium",
    )

    reg.register(
        "chat.search_past",
        chat_search_past,
        summary="Search prior chat conversations (not wiki notes) by query",
        risk="low",
    )
