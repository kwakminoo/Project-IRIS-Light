"""H1 DOM follow-tail / hold (not hidden `_log` QScrollBar)."""

from __future__ import annotations

import inspect
import json
import sys

from iris.ui.qt_bootstrap import ensure_qt_webengine_ready

ensure_qt_webengine_ready()

from PyQt6.QtCore import QEventLoop, QTimer
from PyQt6.QtWidgets import QApplication

_APP = QApplication.instance() or QApplication(sys.argv)

from iris.core.message_parts import TextPart
from iris.ui.chat.chat_panel import ChatPanel

# ponytail: retain closed H1 panels until process exit. Mid-session destroy of a
# QWebEngineView then creating another aborts Windows pytest (0xC0000409).
_KEEPALIVE: list = []

_TALL = "# Scroll\n\n" + ("tall line for body scroll height.\n\n" * 50)

_SCROLL_PROBE = (
    "(function(){"
    "var b=document.body;if(!b)return JSON.stringify({y:0,max:0});"
    "var max=Math.max(0,(b.scrollHeight||0)-(b.clientHeight||0));"
    "return JSON.stringify({y:Math.round(b.scrollTop||0),max:max});"
    "})();"
)


def _settle(ms: int = 200) -> None:
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def _wait_load(view, timeout_ms: int = 15000) -> None:
    loaded = {"ok": False, "done": False}
    loop = QEventLoop()

    def _on_finished(ok: bool) -> None:
        loaded["ok"] = bool(ok)
        loaded["done"] = True
        loop.quit()

    view.loadFinished.connect(_on_finished)
    QTimer.singleShot(timeout_ms, loop.quit)
    if not loaded["done"]:
        loop.exec()
    try:
        view.loadFinished.disconnect(_on_finished)
    except TypeError:
        pass
    assert loaded["done"] and loaded["ok"], "H1 loadFinished failed"


def _run_js(view, script: str, timeout_ms: int = 10000):
    box: dict = {"raw": None, "done": False}
    loop = QEventLoop()

    def _cb(raw) -> None:
        box["raw"] = raw
        box["done"] = True
        loop.quit()

    view.page().runJavaScript(script, _cb)
    QTimer.singleShot(timeout_ms, loop.quit)
    if not box["done"]:
        loop.exec()
    return box["raw"]


def _scroll_state(view) -> dict:
    raw = _run_js(view, _SCROLL_PROBE)
    assert raw is not None, "scroll probe returned None"
    data = json.loads(raw) if isinstance(raw, str) else raw
    assert isinstance(data, dict), data
    return data


def _set_scroll_y(view, y: int) -> None:
    _run_js(
        view,
        "(function(){"
        f"var b=document.body;if(!b)return;"
        f"b.scrollTop={int(y)};"
        "})();",
    )


def _check_failed_load_keeps_ready(app: QApplication) -> None:
    del app
    panel = ChatPanel()
    panel.resize(640, 420)
    panel.show()
    _settle(50)
    host = panel.transcript()
    view = host.view()
    assert view is not None
    host.append_turn(
        "assistant",
        [TextPart(markdown=_TALL)],
        msg_id="ready-0",
    )
    _wait_load(view)
    assert host._page_ready
    host._on_page_load_finished(False)
    assert host._page_ready, "failed loadFinished must not clear _page_ready"
    print("transcript_scroll loadFinished(False) keeps ready ok")
    panel.close()
    _KEEPALIVE.append(panel)


def _check_scroll_hold_follow(app: QApplication, panel: ChatPanel | None = None) -> None:
    """follow-tail must move H1 body.scrollTop; hold must keep it (not `_log` bar)."""
    del app
    owns_panel = panel is None
    if panel is None:
        panel = ChatPanel()
        panel.resize(640, 420)
        panel.show()
    _settle(50)

    assert not panel._log.isVisible(), "legacy `_log` must stay hidden"

    host = panel.transcript()
    view = host.view()
    assert view is not None

    for i in range(6):
        host.append_turn(
            "assistant",
            [TextPart(markdown=_TALL)],
            msg_id=f"scroll-tall-{i}",
        )
    _wait_load(view)
    _settle(300)

    assert hasattr(host, "scroll_to_bottom"), "H1 must expose scroll_to_bottom"
    assert hasattr(host, "scroll_y"), "H1 must expose scroll_y"
    assert hasattr(host, "set_scroll_y"), "H1 must expose set_scroll_y"
    assert hasattr(host, "at_bottom"), "H1 must expose at_bottom"

    # Prove `_scroll_log_to_bottom` targets H1 DOM, not only the hidden QScrollBar.
    src = inspect.getsource(panel._scroll_log_to_bottom)
    assert "scroll_to_bottom" in src or "set_scroll_y" in src, (
        "_scroll_log_to_bottom must call H1 DOM scroll helpers"
    )
    assert "verticalScrollBar" not in src, (
        "_scroll_log_to_bottom must not drive hidden `_log` QScrollBar"
    )

    host.scroll_to_bottom()
    _settle(100)
    assert host.at_bottom(threshold=2), f"expected at bottom y={host.scroll_y()}"

    max_y = 0
    for _ in range(8):
        host.scroll_to_bottom()
        _settle(50)
        max_y = max(max_y, host.scroll_y())
        if max_y > 40:
            break
    assert max_y > 40, f"content not tall enough to hold scroll: max_y={max_y}"
    top_overlay = "getComputedStyle(document.body, '::before').content"
    assert host._run_js_sync(top_overlay) == "none"
    host.set_scroll_y(0)
    assert host._run_js_sync(top_overlay) == "none"

    hold = max(0, max_y // 3)
    host.set_scroll_y(hold)
    _settle(80)
    panel._note_user_log_scroll(hold)
    assert panel._scroll_user_hold, "hold flag not set after mid scroll"
    assert panel._scroll_hold_value == hold
    assert not panel._scroll_follow_tail

    before = host.scroll_y()
    panel._scroll_log_to_bottom()
    _settle(80)
    after = host.scroll_y()
    assert abs(after - hold) <= 4, (
        f"hold must keep Y near {hold}, before={before} after={after}"
    )
    assert not host.at_bottom(threshold=2), f"hold must stay off bottom: y={after}"

    host.scroll_to_bottom()
    _settle(80)
    panel._note_user_log_scroll(host.scroll_y())
    assert panel._scroll_follow_tail
    assert not panel._scroll_user_hold

    host.append_turn(
        "assistant",
        [TextPart(markdown=_TALL)],
        msg_id="scroll-tall-follow",
    )
    _settle(200)
    panel._scroll_log_to_bottom()
    _settle(100)
    assert host.at_bottom(threshold=2), (
        f"follow_tail must move H1 body to bottom: y={host.scroll_y()}"
    )

    print("transcript_scroll hold/follow ok", {"hold": hold, "max_y": max_y})
    if owns_panel:
        panel.close()
        _KEEPALIVE.append(panel)


def _check_dom_patch_preserves_hold(app: QApplication) -> None:
    """After page-ready innerHTML patch, held Y and hold flags must survive."""
    del app
    panel = ChatPanel()
    panel.resize(640, 420)
    panel.show()
    _settle(50)

    host = panel.transcript()
    view = host.view()
    assert view is not None

    host.append_turn(
        "assistant",
        [TextPart(markdown=_TALL)],
        msg_id="patch-tall-0",
    )
    _wait_load(view)
    _settle(100)
    assert host._page_ready, "page must be ready so append uses DOM patch"

    for i in range(1, 6):
        host.append_turn(
            "assistant",
            [TextPart(markdown=_TALL)],
            msg_id=f"patch-tall-{i}",
        )
    _settle(300)

    if hasattr(host, "scroll_to_bottom"):
        host.scroll_to_bottom()
    else:
        state = _scroll_state(view)
        _set_scroll_y(view, int(state.get("max") or 0))
    _settle(80)

    state = _scroll_state(view)
    max_y = int(state.get("max") or 0)
    if hasattr(host, "scroll_y"):
        max_y = max(max_y, host.scroll_y())
    assert max_y > 40, f"content not tall enough: max_y={max_y}"

    hold = max(0, max_y // 3)
    if hasattr(host, "set_scroll_y"):
        host.set_scroll_y(hold)
    else:
        _set_scroll_y(view, hold)
    _settle(80)
    before = _scroll_state(view)
    assert abs(int(before.get("y") or 0) - hold) <= 8, before

    panel._scroll_follow_tail = False
    panel._scroll_user_hold = True
    panel._scroll_hold_value = hold

    host.append_turn(
        "assistant",
        [TextPart(markdown=_TALL)],
        msg_id="patch-after-ready",
    )
    _settle(300)

    assert host._page_ready, "re-land must stay on DOM patch (not setHtml)"
    assert panel._scroll_user_hold, (
        "DOM patch must not flip hold off as if the user scrolled"
    )
    assert not panel._scroll_follow_tail, (
        "DOM patch must not start follow_tail from a patch scroll notify"
    )
    assert panel._scroll_hold_value == hold, (
        f"hold value must stay {hold}, got {panel._scroll_hold_value}"
    )
    after_y = host.scroll_y() if hasattr(host, "scroll_y") else int(
        _scroll_state(view).get("y") or 0
    )
    assert abs(after_y - hold) <= 8, (
        f"held Y must survive DOM patch: want~{hold} after={after_y}"
    )

    print(
        "transcript_scroll dom_patch hold ok",
        {"hold": hold, "after": after_y},
    )
    panel.close()
    _KEEPALIVE.append(panel)


def main() -> int:
    app = QApplication.instance() or _APP
    _check_failed_load_keeps_ready(app)
    _check_scroll_hold_follow(app)
    _check_dom_patch_preserves_hold(app)
    print("transcript_scroll ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
