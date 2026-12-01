"""Exercise the visible H1 transcript in main and IDE companion layouts."""

import sys
import unittest

from iris.ui.qt_bootstrap import ensure_qt_webengine_ready

ensure_qt_webengine_ready()

from PyQt6.QtWidgets import QApplication, QVBoxLayout, QWidget

_APP = QApplication.instance() or QApplication(sys.argv)

from iris.ui.chat._check_h1_wheel_hit import _check_host_wheel_moves_scroll
from iris.ui.chat._check_transcript_scroll import (
    _check_dom_patch_preserves_hold,
    _check_scroll_hold_follow,
)
from iris.ui.chat.chat_panel import ChatLogTextEdit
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
