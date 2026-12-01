"""W18-08 product cancellation and lifecycle regressions."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from threading import Event

import pytest

from iris.knowledge import pdf_export


def test_failed_pdf_child_preserves_existing_target_and_leaves_no_new_partial(tmp_path):
    original = tmp_path / "original.pdf"
    original.write_bytes(b"existing verified user document")
    fresh = tmp_path / "fresh.pdf"

    def scribble(args, **_kwargs):
        Path(args[args.index("--out") + 1]).write_bytes(b"partial child output")
        return SimpleNamespace(returncode=1, stdout="", stderr="child failed")

    class FailedChild:
        def __init__(self, args, **kwargs):
            self._result = scribble(args, **kwargs)
            self.returncode = 1

        def communicate(self, timeout=None):
            return self._result.stdout, self._result.stderr

        def poll(self):
            return self.returncode

    with (patch.object(pdf_export, "trace"),
          patch.object(pdf_export.subprocess, "run", side_effect=scribble),
          patch.object(pdf_export.subprocess, "Popen", side_effect=FailedChild)):
        assert not pdf_export.save_pdf("replacement", original)["ok"]
        assert not pdf_export.save_pdf("new document", fresh)["ok"]

    assert original.read_bytes() == b"existing verified user document"
    assert not fresh.exists()
    assert set(tmp_path.iterdir()) == {original}


def test_pdf_cancel_before_spawn_preserves_target(tmp_path):
    target = tmp_path / "old.pdf"
    target.write_bytes(b"existing verified user document")
    with (patch.object(pdf_export, "trace"),
          patch.object(pdf_export.subprocess, "run", side_effect=AssertionError("spawned")),
          patch.object(pdf_export.subprocess, "Popen", side_effect=AssertionError("spawned"))):
        result = pdf_export.save_pdf("new document", target, cancelled=lambda: True)
    assert not result["ok"]
    assert target.read_bytes() == b"existing verified user document"


def test_pdf_cancel_during_child_kills_it_and_removes_staging(tmp_path):
    from subprocess import TimeoutExpired

    started = Event()
    killed = Event()

    class SlowChild:
        def __init__(self, args, **_kwargs):
            Path(args[args.index("--out") + 1]).write_bytes(b"partial child output")
            self.returncode = None

        def communicate(self, timeout=None):
            if not killed.is_set():
                started.set()
                raise TimeoutExpired("pdf", timeout)
            return "", ""

        def poll(self):
            return self.returncode

        def kill(self):
            self.returncode = -9
            killed.set()

    with (patch.object(pdf_export, "trace"),
          patch.object(pdf_export.subprocess, "Popen", side_effect=SlowChild)):
        result = pdf_export.save_pdf("new document", tmp_path / "new.pdf",
                                     cancelled=started.is_set)
    assert not result["ok"] and killed.is_set()
    assert list(tmp_path.iterdir()) == []


def test_pdf_worker_cancellation_reaches_child(tmp_path):
    from iris.ui.workers.pdf_export_worker import PdfExportWorker

    started = Event()
    saw_cancel = Event()

    def fake_save(_text, _dest, *, cancelled):
        started.set()
        assert saw_cancel.wait(3)
        assert cancelled()
        return {"ok": False, "error": "cancelled"}

    worker = PdfExportWorker("text", tmp_path / "out.pdf")
    with patch.object(pdf_export, "save_pdf", side_effect=fake_save):
        worker.start()
        try:
            assert started.wait(3)
            worker.request_cancel()
            saw_cancel.set()
            assert worker.wait(3000)
        finally:
            saw_cancel.set()
            worker.wait(3000)


def test_window_close_tracks_active_pdf_export_worker(tmp_path):
    from iris.ui.window.main_window import MainWindow
    from iris.ui.workers.pdf_export_worker import PdfExportWorker

    worker = PdfExportWorker("text", tmp_path / "out.pdf")
    worker.isRunning = lambda: True
    host = SimpleNamespace(findChildren=lambda cls: [worker] if cls is PdfExportWorker else [])
    assert worker in MainWindow._closing_workers(host)


def test_cancelled_pdf_export_callback_cannot_land_late_success():
    from iris.ui.window.main_window import MainWindow

    chat = SimpleNamespace(set_generating=Mock(), append_message_instant=Mock())
    window = SimpleNamespace(
        _pdf_export_turn_id="", _chat=chat, _record_history=Mock(),
        _restore_after_pdf_slot=Mock(),
    )
    with patch.object(pdf_export, "trace"):
        MainWindow._on_pdf_export_ok(window, "old-turn", "C:/late.pdf")
        MainWindow._on_pdf_export_err(window, "old-turn", "late failure")
    chat.set_generating.assert_not_called()
    chat.append_message_instant.assert_not_called()
    window._record_history.assert_not_called()
    window._restore_after_pdf_slot.assert_not_called()


def test_close_stops_lifecycle_timers():
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QApplication
    from iris.ui.window.lifecycle_close import LIFECYCLE_TIMER_ATTRS, stop_lifecycle_timers

    app = QApplication.instance() or QApplication([])
    host = SimpleNamespace()
    for name in LIFECYCLE_TIMER_ATTRS:
        timer = QTimer()
        timer.setInterval(60_000)
        timer.start()
        assert timer.isActive()
        setattr(host, name, timer)
    stopped = stop_lifecycle_timers(host)
    assert set(stopped) == set(LIFECYCLE_TIMER_ATTRS)
    for name in LIFECYCLE_TIMER_ATTRS:
        assert not getattr(host, name).isActive()
    del app


def test_close_phases_continue_after_mid_failure():
    from iris.ui.window.lifecycle_close import run_close_phases

    ran: list[str] = []

    def boom() -> None:
        raise RuntimeError("mid phase failed")

    failed = run_close_phases(
        [
            ("early", lambda: ran.append("early")),
            ("mid", boom),
            ("audio", lambda: ran.append("audio")),
        ]
    )
    assert failed == ["mid"]
    assert ran == ["early", "audio"]


def test_pcm_player_stop_idempotent():
    from PyQt6.QtWidgets import QApplication
    from iris.audio.pcm_player import PcmPlayer

    app = QApplication.instance() or QApplication([])
    player = PcmPlayer()
    player.stop()
    player.stop()
    assert not player.is_open()
    assert not player.is_busy()
    player.deleteLater()
    app.processEvents()


def test_release_window_audio_clears_echo_disconnects_and_drains():
    from iris.ui.window.lifecycle_close import release_window_audio

    echo = Mock()
    pcm_disc = Mock()
    media_disc = Mock()
    pcm = SimpleNamespace(
        stop=Mock(),
        speakers_opened=SimpleNamespace(disconnect=pcm_disc),
        drained=SimpleNamespace(disconnect=pcm_disc),
        failed=SimpleNamespace(disconnect=pcm_disc),
    )
    media = SimpleNamespace(
        stop=Mock(),
        setAudioOutput=Mock(),
        setSource=Mock(),
        playbackStateChanged=SimpleNamespace(disconnect=media_disc),
    )
    alert_player = SimpleNamespace(
        stop=Mock(),
        speakers_opened=SimpleNamespace(disconnect=Mock()),
        drained=SimpleNamespace(disconnect=Mock()),
        failed=SimpleNamespace(disconnect=Mock()),
    )
    host = SimpleNamespace(
        _mic=SimpleNamespace(set_echo_source=echo),
        _pcm_player=pcm,
        _media_player=media,
        _alert_speaker=SimpleNamespace(stop=Mock(), _player=alert_player),
    )
    with patch(
        "iris.ui.window.lifecycle_close.drain_delete_later",
        Mock(return_value=None),
    ) as drain:
        steps = release_window_audio(host)
    assert steps == ["mic_echo", "alert", "pcm", "media", "drain"]
    echo.assert_called_once_with(None)
    host._alert_speaker.stop.assert_called_once()
    alert_player.stop.assert_called_once()
    pcm.stop.assert_called_once()
    media.stop.assert_called_once()
    media.setAudioOutput.assert_called_once_with(None)
    media_disc.assert_called_once()
    assert pcm_disc.call_count == 3
    drain.assert_called_once()


def test_disconnect_run_slot_workers_and_join_are_idempotent():
    from iris.ui.window.lifecycle_close import (
        disconnect_run_slot_workers,
        disconnect_worker_signals,
        join_run_slot_workers,
    )

    assert disconnect_worker_signals(None) == 0
    disc = Mock()
    worker = SimpleNamespace(
        isRunning=lambda: True,
        request_cancel=Mock(),
        wait=Mock(),
        finished_ok=SimpleNamespace(disconnect=disc),
        failed=SimpleNamespace(disconnect=disc),
        content_chunk=SimpleNamespace(disconnect=disc),
    )
    assert disconnect_worker_signals(worker) >= 3
    host = SimpleNamespace(_runs=SimpleNamespace(all_slots=lambda: [SimpleNamespace(worker=worker)]))
    assert disconnect_run_slot_workers(host) >= 3
    join_run_slot_workers(host, timeout_ms=10)
    worker.request_cancel.assert_called()
    worker.wait.assert_called()
    assert disconnect_run_slot_workers(SimpleNamespace(_runs=None)) == 0
    join_run_slot_workers(SimpleNamespace(_runs=None))


def test_release_chat_transcript_calls_h1_release_and_drains():
    from iris.ui.window.lifecycle_close import release_chat_transcript

    release = Mock()
    host = SimpleNamespace(
        _chat=SimpleNamespace(transcript=lambda: SimpleNamespace(release_webengine=release))
    )
    with patch(
        "iris.ui.window.lifecycle_close.drain_delete_later",
        Mock(return_value=None),
    ) as drain:
        assert release_chat_transcript(host) is True
    release.assert_called_once()
    drain.assert_called_once()
    assert release_chat_transcript(SimpleNamespace(_chat=None)) is False


def test_drain_delete_later_posts_deferred_delete_events():
    from PyQt6.QtCore import QCoreApplication, QEvent, Qt
    from PyQt6.QtWidgets import QApplication, QWidget

    from iris.ui.window.lifecycle_close import (
        finish_test_mode_window,
        qobject_alive,
        wait_until_qobject_destroyed,
    )

    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    widget = QWidget()
    widget.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
    widget.deleteLater()
    assert wait_until_qobject_destroyed(widget, rounds=40)
    assert not qobject_alive(widget)

    other = QWidget()
    assert finish_test_mode_window(other)
    assert not qobject_alive(other)
    # Ensure helper still no-ops on already-dead refs.
    assert finish_test_mode_window(other) is True
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


def test_safe_disconnect_and_release_helpers_are_idempotent():
    from iris.ui.window.lifecycle_close import (
        clear_mic_echo_source,
        release_media_player,
        release_pcm_player,
        safe_disconnect,
    )

    assert safe_disconnect(SimpleNamespace(), "missing") is False
    clear_mic_echo_source(None)
    release_pcm_player(None)
    release_media_player(None)
    boom = SimpleNamespace(
        stop=Mock(side_effect=RuntimeError("already gone")),
        setAudioOutput=Mock(side_effect=RuntimeError("gone")),
        setSource=Mock(side_effect=RuntimeError("gone")),
        playbackStateChanged=SimpleNamespace(
            disconnect=Mock(side_effect=TypeError("no connections"))
        ),
        speakers_opened=SimpleNamespace(disconnect=Mock(side_effect=TypeError("x"))),
        drained=SimpleNamespace(disconnect=Mock(side_effect=TypeError("x"))),
        failed=SimpleNamespace(disconnect=Mock(side_effect=TypeError("x"))),
    )
    release_pcm_player(boom)
    release_media_player(boom)
    release_pcm_player(boom)
    release_media_player(boom)


@pytest.mark.parametrize("fault", ["control", "approval", "pinned", "slot_scan"])
def test_close_still_shuts_down_engine_when_early_cleanup_raises(fault):
    from PyQt6.QtGui import QCloseEvent
    from PyQt6.QtWidgets import QApplication, QMainWindow
    from iris.ui.window.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    window = MainWindow.__new__(MainWindow)
    QMainWindow.__init__(window)
    engine = SimpleNamespace(shutdown=Mock())
    chat_worker = SimpleNamespace(isRunning=lambda: True, request_cancel=Mock(), wait=Mock())
    window._db = None
    window._setup_wizard = None
    window._app_closing = False
    window._runs = SimpleNamespace(
        all_slots=Mock(side_effect=RuntimeError("scan failed") if fault == "slot_scan" else None,
                       return_value=[SimpleNamespace(worker=chat_worker)]),
    )
    window._pinned_monitor = SimpleNamespace(stop=Mock(
        side_effect=RuntimeError("monitor failed") if fault == "pinned" else None,
    ))
    try:
        with (patch.object(window, "_closing_workers", return_value=[]),
              patch.object(window, "_stop_email_idle_worker", create=True),
              patch("iris.ui.workers.ollama_workers.stop_ollama_login_watch"),
              patch.object(pdf_export, "trace"),
              patch("iris.ui.chat.shell_gate.cancel_pending_approvals",
                    side_effect=RuntimeError("approval failed") if fault == "approval" else None),
              patch("iris.ui.window.main_window.stop_control_surface",
                    side_effect=RuntimeError("stop failed") if fault == "control" else None),
              patch.object(QApplication, "instance", return_value=None),
              patch("iris.engine.shared_engine", return_value=engine)):
            event = QCloseEvent()
            window.closeEvent(event)
        engine.shutdown.assert_called_once()
        if fault != "slot_scan":
            # Early cancel + join_run_slot_workers cancel (chat+sidecar close path).
            assert chat_worker.request_cancel.call_count >= 1
            chat_worker.wait.assert_called()
    finally:
        window.deleteLater()
        app.processEvents()


def test_close_defers_while_routine_worker_is_running():
    from PyQt6.QtWidgets import QApplication, QMainWindow
    from iris.ui.window.main_window import MainWindow
    from iris.ui.workers.backend_call import BackendRoute
    from iris.ui.workers.routine_run_worker import RoutineRunWorker

    app = QApplication.instance() or QApplication([])
    window = MainWindow.__new__(MainWindow)
    QMainWindow.__init__(window)
    release = Event()

    class RunningRoutine(RoutineRunWorker):
        def run(self):
            release.wait(5)

    worker = RunningRoutine(1, BackendRoute(backend="ollama", model="gpt-oss:20b"), parent=window)
    worker.start()
    try:
        assert worker.isRunning()
        assert worker in MainWindow._closing_workers(window)
    finally:
        release.set()
        worker.wait(2000)
        window.deleteLater()
        app.processEvents()


def test_routine_wake_registration_retries_after_a_failure():
    from iris.system.routine_wake import WakeStatus
    from iris.ui.window.main_window import MainWindow

    window = SimpleNamespace(
        _db=object(), _routine_wake_wanted=None,
        _live_activity=SimpleNamespace(append_instant_line=Mock()),
    )
    desired = [SimpleNamespace(wake_when_closed=True, enabled=True)]
    statuses = [WakeStatus(False, "registration failed"), WakeStatus(True, "registered")]
    with (patch("iris.storage.routines.list_routines", return_value=desired),
          patch("iris.system.routine_wake.is_supported", return_value=True),
          patch("iris.system.routine_wake.sync", side_effect=statuses) as sync):
        MainWindow._sync_routine_wake(window)
        MainWindow._sync_routine_wake(window)
        MainWindow._sync_routine_wake(window)
    assert sync.call_count == 2
    assert window._routine_wake_wanted is True
