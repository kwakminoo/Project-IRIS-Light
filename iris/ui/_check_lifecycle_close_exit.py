"""Deterministic closeEvent exit smoke — no live model.

Boots a minimal MainWindow shell with lifecycle timers started, runs the real
closeEvent path, asserts timers stopped, then quits with exit 0.
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch


def main() -> int:
    # Offscreen is enough: we exercise closeEvent + QTimer.stop, not pixels.
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from PyQt6.QtCore import QTimer
    from PyQt6.QtGui import QCloseEvent
    from PyQt6.QtWidgets import QApplication, QMainWindow

    from iris.knowledge import pdf_export
    from iris.ui.window.lifecycle_close import LIFECYCLE_TIMER_ATTRS
    from iris.ui.window.main_window import MainWindow

    app = QApplication.instance() or QApplication(["iris-lifecycle-close-exit"])
    app.setQuitOnLastWindowClosed(False)

    window = MainWindow.__new__(MainWindow)
    QMainWindow.__init__(window)
    window._app_closing = False
    window._db = None
    window._setup_wizard = None
    window._runs = SimpleNamespace(all_slots=lambda: [])
    window._pinned_monitor = SimpleNamespace(stop=Mock())
    window._call_monitor = SimpleNamespace(stop=Mock())
    window._alert_speaker = SimpleNamespace(stop=Mock())
    window._learning = SimpleNamespace(interrupt_on_shutdown=Mock())
    window._learning_worker = None
    window._tts_cancelled_workers = []
    window._tts_warmup_worker = None
    window._tts_bootstrap_worker = None
    window._mic_bootstrap_worker = None
    window._stt_queue = SimpleNamespace(is_busy=lambda: False, clear_pending=Mock())
    window._tts_worker = None
    window._mic = SimpleNamespace(set_echo_source=Mock())
    window._media_player = SimpleNamespace(
        stop=Mock(),
        setAudioOutput=Mock(),
        setSource=Mock(),
        playbackStateChanged=SimpleNamespace(disconnect=Mock()),
    )
    window._pcm_player = SimpleNamespace(
        stop=Mock(),
        speakers_opened=SimpleNamespace(disconnect=Mock()),
        drained=SimpleNamespace(disconnect=Mock()),
        failed=SimpleNamespace(disconnect=Mock()),
    )
    window._email_chat_worker = None
    window._boot_checks_worker = None
    window._ollama_cleanup_worker = None
    window._history_embed_worker = None
    window._handoff_summary_worker = None
    window._chat_title_workers = []
    window._routine_worker = None
    window._startup_health_worker = None
    window._core_warm_worker = None
    window._hermes_health_worker = None
    window._metrics_worker = SimpleNamespace(request_stop=Mock(), wait=Mock())
    window._api_quota_worker = SimpleNamespace(request_stop=Mock(), wait=Mock())
    window._voice_runtime = SimpleNamespace(shutdown=Mock())
    window._iris_ide_window = None
    window._ide_session = SimpleNamespace(ide_id="")

    for name in LIFECYCLE_TIMER_ATTRS:
        timer = QTimer(window)
        timer.setInterval(60_000)
        timer.start()
        setattr(window, name, timer)

    engine = SimpleNamespace(shutdown=Mock())
    try:
        with (
            patch.object(window, "_closing_workers", return_value=[]),
            patch.object(window, "_stop_email_idle_worker", create=True),
            patch.object(window, "_stop_mic_listen", create=True),
            patch.object(window, "_stop_tts_playback", create=True),
            patch("iris.ui.workers.ollama_workers.stop_ollama_login_watch"),
            patch.object(pdf_export, "trace"),
            patch("iris.ui.chat.shell_gate.cancel_pending_approvals"),
            patch("iris.ui.window.main_window.stop_control_surface"),
            patch("iris.engine.shared_engine", return_value=engine),
        ):
            event = QCloseEvent()
            window.closeEvent(event)
        if not window._app_closing:
            print("FAIL: _app_closing not set", file=sys.stderr)
            return 2
        active = [n for n in LIFECYCLE_TIMER_ATTRS if getattr(window, n).isActive()]
        if active:
            print(f"FAIL: timers still active: {active}", file=sys.stderr)
            return 3
        engine.shutdown.assert_called_once()
        window._mic.set_echo_source.assert_called_once_with(None)
        window._media_player.stop.assert_called_once()
        window._media_player.setAudioOutput.assert_called_once_with(None)
        window._pcm_player.stop.assert_called_once()
        window._voice_runtime.shutdown.assert_called_once()
    finally:
        window.deleteLater()
        app.processEvents()
        app.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
