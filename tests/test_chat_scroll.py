"""Exercise the visible H1 transcript in main and IDE companion layouts."""

import sys
import unittest

from iris.ui.qt_bootstrap import ensure_qt_webengine_ready

ensure_qt_webengine_ready()

from PyQt6.QtWidgets import QApplication, QVBoxLayout, QWidget

_APP = QApplication.instance() or QApplication(sys.argv)

from iris.ui.chat._check_h1_wheel_hit import _check_host_wheel_moves_scroll, _wheel_on
from iris.ui.chat._check_transcript_scroll import (
    _check_dom_patch_preserves_hold,
    _check_scroll_hold_follow,
    _settle, _wait_load, _run_js, _scroll_state, _TALL,
)
from iris.ui.chat.chat_panel import ChatLogTextEdit, ChatPanel
from iris.core.message_parts import TextPart
from iris.ui.chat.transcript_h1 import _SCROLL_BRIDGE_JS, _page_css
from iris.ui.workspaces.workspace_iris_chat import WorkspaceIrisPanel

# ponytail: mid-session deleteLater+DeferredDelete of a WebEngine host, then
# creating the next WorkspaceIrisPanel, aborts Windows pytest (0xC0000409).
# Keep closed companion windows for process lifetime (see response_end).
_KEEPALIVE: list[QWidget] = []


class ChatScrollTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = _APP

    def test_chat_has_no_top_shadow_or_fade(self):
        self.assertFalse("body::before" in _page_css(), "top fade CSS remains")
        self.assertNotIn("is-scrolled", _SCROLL_BRIDGE_JS)
        log = ChatLogTextEdit()
        self.assertIsNone(log.viewport().graphicsEffect())

    def test_dom_scroll_updates_hold_and_downward_wheel_never_jumps_up(self):
        panel = ChatPanel()
        panel.resize(640, 420)
        panel.show()
        _settle(50)
        host = panel.transcript()
        view = host.view()
        try:
            host.append_turn('assistant', [TextPart(markdown=_TALL * 3)], msg_id='scroll-regression')
            _wait_load(view)
            _settle(200)
            _run_js(view, 'document.body.scrollTop=1234;')
            _settle(150)
            self.assertEqual(_scroll_state(view)['y'], 1234)
            self.assertEqual(host._scroll_y_cache, 1234)
            self.assertEqual(panel._scroll_hold_value, 1234)
            self.assertFalse(panel._scroll_follow_tail)

            # Exercise the real bridge, without injecting cached positions or hold flags.
            _wheel_on(host, angle_y=-120)
            _wheel_on(view, angle_y=-120)
            _settle(150)
            self.assertEqual(_scroll_state(view)['y'], 1474)
            self.assertEqual(panel._scroll_hold_value, 1474)
            panel.begin_transcript_stream()
            panel.push_transcript_chunk('A new streamed answer.\n\n')
            _settle(150)
            self.assertEqual(_scroll_state(view)['y'], 1474)
            view.page().runJavaScript('document.body.scrollTop=1600;')
            panel.push_transcript_chunk('More text while scrolling.\n\n')
            _settle(150)
            self.assertEqual(_scroll_state(view)['y'], 1600)
            panel.finish_transcript_stream()
            _settle(150)
            self.assertEqual(_scroll_state(view)['y'], 1600)
            panel._log.verticalScrollBar().setRange(0, 50)
            _settle(100)
            self.assertEqual(_scroll_state(view)['y'], 1600)

            _run_js(view, 'document.body.scrollTop=document.body.scrollHeight;')
            _settle(150)
            self.assertTrue(panel._scroll_follow_tail)
            panel.append_message_instant('Iris', _TALL)
            _settle(200)
            state = _scroll_state(view)
            self.assertLessEqual(abs(state['max'] - state['y']), 2)
        finally:
            panel.close()
            _KEEPALIVE.append(panel)

    def test_wrapper_wheel_uses_current_dom_before_scroll_notification(self):
        panel = ChatPanel()
        panel.resize(640, 420)
        panel.show()
        _settle(50)
        host = panel.transcript()
        view = host.view()
        try:
            host.append_turn('assistant', [TextPart(markdown=_TALL * 3)], msg_id='wheel-regression')
            _wait_load(view)
            _settle(200)
            view.page().runJavaScript('document.body.scrollTop=1234;')
            _wheel_on(host, angle_y=-120)
            _settle(150)
            self.assertEqual(_scroll_state(view)['y'], 1354)
        finally:
            panel.close()
            _KEEPALIVE.append(panel)

    def test_main_and_companion(self):
        _check_scroll_hold_follow(self.app)
        _check_dom_patch_preserves_hold(self.app)
        _check_host_wheel_moves_scroll(self.app)
        for mode in ("Email", "Calendar"):
            with self.subTest(mode=mode):
                window = QWidget()
                window.resize(480, 720)
                workspace = WorkspaceIrisPanel(
                    name_prefix=mode, placeholder="test", parent=window
                )
                QVBoxLayout(window).addWidget(workspace)
                window.show()
                try:
                    _check_scroll_hold_follow(self.app, workspace.chat)
                finally:
                    # Keep closed windows alive for the rest of the process; do not
                    # deleteLater between modes (Windows WebEngine 0xC0000409).
                    window.hide()
                    _KEEPALIVE.append(window)


if __name__ == "__main__":
    unittest.main()
