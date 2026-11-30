"""MainWindow close phases — stop timers and isolate teardown steps.

Each phase runs in its own try/except so a mid-close failure cannot skip
later audio/voice cleanup. Timers are listed once; closeEvent stops them
before other cleanup.

Audio release is ordered: clear mic echo → stop alert/pcm/media → disconnect
signals → drop QMediaPlayer audio output → drain deleteLater. That avoids
post-destroy ACCESS_VIOLATION from QAudioSink/QMediaPlayer finalizers.
"""

from __future__ import annotations

import gc
import os
from collections.abc import Callable

# Periodic QTimer attrs on MainWindow that must stop before Qt teardown.
LIFECYCLE_TIMER_ATTRS: tuple[str, ...] = (
    "_calendar_remind_timer",
    "_history_embed_timer",
    "_routine_timer",
    "_ide_session_watch",
    "_companion_sync_timer",
    "_tts_pump_timer",
    "_stt_ux_slow_timer",
    "_agent_log_timer",
)

_PCM_SIGNAL_NAMES: tuple[str, ...] = ("speakers_opened", "drained", "failed")

# Chat/sidecar worker UI signals that must not fire into a dying MainWindow.
_CHAT_WORKER_SIGNAL_NAMES: tuple[str, ...] = (
    "finished_ok",
    "failed",
    "content_chunk",
    "tool_progress",
    "reasoning",
    "app_ui",
    "connecting",
    "switched",
    "cooled",
    "usage",
    "thinking_started",
    "thinking_chunk",
    "thinking_done",
)


def stop_lifecycle_timers(host) -> list[str]:
    """Stop each lifecycle QTimer on *host* if present. Return stopped names."""
    stopped: list[str] = []
    for name in LIFECYCLE_TIMER_ATTRS:
        timer = getattr(host, name, None)
        if timer is None:
            continue
        stop = getattr(timer, "stop", None)
        if not callable(stop):
            continue
        try:
            stop()
        except Exception:
            continue
        stopped.append(name)
    return stopped


def run_close_phases(phases: list[tuple[str, Callable[[], None]]]) -> list[str]:
    """Run each named phase in isolation. Return names that raised; never re-raise."""
    failed: list[str] = []
    for name, action in phases:
        try:
            action()
        except Exception:
            failed.append(name)
    return failed


def lifecycle_trace(msg: str) -> None:
    """Optional close-path breadcrumb. On only when IRIS_LIFECYCLE_TRACE is truthy."""
    flag = os.environ.get("IRIS_LIFECYCLE_TRACE", "").strip().lower()
    if flag not in {"1", "true", "yes", "on"}:
        return
    try:
        from iris.knowledge.pdf_export import trace

        trace(msg)
    except Exception:
        pass


def safe_disconnect(owner, signal_name: str) -> bool:
    """Disconnect all slots on *owner.signal_name*. Idempotent; never raises."""
    signal = getattr(owner, signal_name, None)
    if signal is None:
        return False
    disconnect = getattr(signal, "disconnect", None)
    if not callable(disconnect):
        return False
    try:
        disconnect()
        return True
    except (TypeError, RuntimeError, AttributeError):
        return False


def drain_delete_later(*, rounds: int = 3, deferred: bool = True) -> None:
    """Pump the event loop so pending QObject.deleteLater work can finish.

    Qt6 often leaves DeferredDelete queued until sendPostedEvents explicitly
    drains that type; processEvents alone is not enough under pytest capture.

    Use deferred=False inside closeEvent: pumping DeferredDelete on *self*
    while the close stack is live invalidates the SIP wrapper early and
    postpones real C++ destroy until later tests (0xC0000409 race).
    """
    try:
        from PyQt6.QtCore import QCoreApplication, QEvent
        from PyQt6.QtWidgets import QApplication
    except Exception:
        return
    app = QApplication.instance()
    if app is None:
        return
    process = getattr(app, "processEvents", None)
    if not callable(process):
        return
    for _ in range(max(1, int(rounds))):
        if deferred:
            try:
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            except Exception:
                pass
        try:
            process()
        except Exception:
            break


def qobject_alive(obj) -> bool:
    """True while the SIP/C++ QObject instance still exists."""
    if obj is None:
        return False
    try:
        obj.objectName()
    except RuntimeError:
        return False
    return True


def wait_until_qobject_destroyed(obj, *, rounds: int = 100) -> bool:
    """Drain DeferredDelete until *obj* is gone. Return True if destroyed."""
    if not qobject_alive(obj):
        return True
    for _ in range(max(1, int(rounds))):
        drain_delete_later(rounds=1)
        if not qobject_alive(obj):
            return True
    return not qobject_alive(obj)


def finish_test_mode_window(window, *extra_refs) -> bool:
    """Close + deleteLater a test_mode MainWindow and drop lingering refs.

    Product close skips app.quit() in test_mode, so the shared QApplication
    keeps the window alive unless the harness drains DeferredDelete here.
    Returns True when the C++ instance is gone.
    """
    for ref in extra_refs:
        if ref is None:
            continue
        try:
            set_parent = getattr(ref, "setParent", None)
            if callable(set_parent):
                set_parent(None)
        except Exception:
            pass
        try:
            delete_later = getattr(ref, "deleteLater", None)
            if callable(delete_later):
                delete_later()
        except Exception:
            pass

    if qobject_alive(window):
        try:
            # Ensure transcript Chromium is dropped even if close phases raced.
            release_chat_transcript(window)
        except Exception:
            pass
        try:
            stop_lifecycle_timers(window)
        except Exception:
            pass
        try:
            from PyQt6.QtCore import Qt

            window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        except Exception:
            pass
        try:
            window.close()
        except Exception:
            pass
        # deleteLater only after close() returned (not inside closeEvent).
        try:
            window.deleteLater()
        except Exception:
            pass

    if wait_until_qobject_destroyed(window, rounds=80):
        gc.collect()
        drain_delete_later(rounds=5)
        return True

    # Last resort: forced C++ delete so later H1/WebEngine tests cannot race
    # a deferred "[APP] main window destroyed".
    try:
        from PyQt6 import sip

        if qobject_alive(window) and not sip.isdeleted(window):
            sip.delete(window)
    except Exception:
        pass
    gc.collect()
    drain_delete_later(rounds=20)
    return not qobject_alive(window)


def clear_mic_echo_source(mic) -> None:
    """Drop mic far-end pointer so recorder cannot touch a dying PcmPlayer."""
    if mic is None:
        return
    setter = getattr(mic, "set_echo_source", None)
    if not callable(setter):
        return
    try:
        setter(None)
    except Exception:
        pass


def release_pcm_player(player) -> None:
    """Disconnect PcmPlayer signals and stop sink (idempotent)."""
    if player is None:
        return
    for name in _PCM_SIGNAL_NAMES:
        safe_disconnect(player, name)
    stop = getattr(player, "stop", None)
    if not callable(stop):
        return
    try:
        stop()
    except Exception:
        pass


def release_media_player(player) -> None:
    """Stop QMediaPlayer, disconnect state slots, drop audio output + source."""
    if player is None:
        return
    safe_disconnect(player, "playbackStateChanged")
    stop = getattr(player, "stop", None)
    if callable(stop):
        try:
            stop()
        except Exception:
            pass
    set_out = getattr(player, "setAudioOutput", None)
    if callable(set_out):
        try:
            set_out(None)
        except Exception:
            pass
    set_source = getattr(player, "setSource", None)
    if callable(set_source):
        try:
            from PyQt6.QtCore import QUrl

            set_source(QUrl())
        except Exception:
            pass


def release_window_audio(host) -> list[str]:
    """Ordered MainWindow audio teardown. Returns step names that ran."""
    done: list[str] = []
    lifecycle_trace("[APP] audio release begin")
    clear_mic_echo_source(getattr(host, "_mic", None))
    done.append("mic_echo")

    alert = getattr(host, "_alert_speaker", None)
    if alert is not None:
        stop = getattr(alert, "stop", None)
        if callable(stop):
            try:
                stop()
            except Exception:
                pass
        release_pcm_player(getattr(alert, "_player", None))
        done.append("alert")

    release_pcm_player(getattr(host, "_pcm_player", None))
    done.append("pcm")
    release_media_player(getattr(host, "_media_player", None))
    done.append("media")
    drain_delete_later(rounds=3)
    done.append("drain")
    lifecycle_trace("[APP] audio release done")
    return done


def disconnect_worker_signals(worker) -> int:
    """Disconnect chat-worker UI signals. Return how many names disconnected."""
    if worker is None:
        return 0
    count = 0
    for name in _CHAT_WORKER_SIGNAL_NAMES:
        if safe_disconnect(worker, name):
            count += 1
    return count


def disconnect_run_slot_workers(host) -> int:
    """Disconnect signals on every ChatRunSlot worker. Idempotent."""
    runs = getattr(host, "_runs", None)
    if runs is None:
        return 0
    all_slots = getattr(runs, "all_slots", None)
    if not callable(all_slots):
        return 0
    total = 0
    try:
        slots = list(all_slots())
    except Exception:
        return 0
    for slot in slots:
        total += disconnect_worker_signals(getattr(slot, "worker", None))
    return total


def join_run_slot_workers(host, *, timeout_ms: int = 3000) -> None:
    """Wait harder for IrisAgentChatWorker threads before Qt destroy."""
    runs = getattr(host, "_runs", None)
    if runs is None:
        return
    all_slots = getattr(runs, "all_slots", None)
    if not callable(all_slots):
        return
    try:
        slots = list(all_slots())
    except Exception:
        return
    for slot in slots:
        worker = getattr(slot, "worker", None)
        if worker is None:
            continue
        running = getattr(worker, "isRunning", None)
        if not callable(running) or not running():
            continue
        cancel = getattr(worker, "request_cancel", None)
        if callable(cancel):
            try:
                cancel()
            except Exception:
                pass
        wait = getattr(worker, "wait", None)
        if callable(wait):
            try:
                wait(int(timeout_ms))
            except Exception:
                pass


def release_chat_transcript(host) -> bool:
    """Tear down H1 QWebEngineView before MainWindow destroy. Return True if ran."""
    chat = getattr(host, "_chat", None)
    if chat is None:
        return False
    getter = getattr(chat, "transcript", None)
    if not callable(getter):
        return False
    try:
        transcript = getter()
    except Exception:
        return False
    release = getattr(transcript, "release_webengine", None)
    if not callable(release):
        return False
    try:
        release()
    except Exception:
        return False
    drain_delete_later(rounds=5)
    return True
