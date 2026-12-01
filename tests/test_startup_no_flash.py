"""Startup does not re-arm visible panels or flash the orb."""

from types import SimpleNamespace

from iris.ui.window.main_window import MainWindow
from iris.ui.window.startup_intro import _OrbBootProxy


def test_boot_intro_arms_orb_without_glitch():
    seen = []
    orb = SimpleNamespace(set_boot_reveal=lambda value: seen.append(("reveal", value)),
                          set_boot_glitch=lambda value: seen.append(("glitch", value)))
    _OrbBootProxy(orb).arm()
    assert seen == [("reveal", 0.0), ("glitch", 0.0)]


def test_boot_sequence_does_not_rearm_already_hidden_panels(monkeypatch):
    from iris.ui.window import main_window

    scheduled = []
    monkeypatch.setattr(main_window.QTimer, "singleShot", lambda *args: scheduled.append(args))
    calls = []
    window = SimpleNamespace(_intro=SimpleNamespace(
        prepare_hidden=lambda: calls.append("rearm"),
        start=lambda: calls.append("start")),
        _start_boot_checks=lambda: None, _refresh_models=lambda **_: calls.append("models"))
    MainWindow._begin_boot_sequence(window)
    assert calls == ["start", "models"]
