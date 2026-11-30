"""채팅 패널."""

from __future__ import annotations

import html
import os
import time
from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from PyQt6.QtCore import QEvent, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QCursor,
    QDragEnterEvent,
    QDropEvent,
    QFont,
    QGuiApplication,
    QImage,
    QLinearGradient,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPalette,
    QTextBlockFormat,
    QTextCursor,
    QTextOption,
    QWheelEvent,
)
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QGraphicsEffect,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QMessageBox,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

# 모델 콤보 아이템 메타 (addItem UserRole = runtime name)
_ROLE_SUPPORTS_TOOLS = int(Qt.ItemDataRole.UserRole) + 1
_ROLE_REQUIRES_SUB = int(Qt.ItemDataRole.UserRole) + 2
_ROLE_PROVIDER_NAME = int(Qt.ItemDataRole.UserRole) + 3
_COLOR_MODEL_DEFAULT = QColor("#38bdf8")  # 도구 지원·일반 선택 가능 — 밝은 푸른색
_COLOR_MODEL_NO_TOOLS = QColor("#9ca3af")  # 도구 미지원 — 회색
_COLOR_MODEL_PRO = QColor("#fca5a5")  # Pro/구독 — 옅은 붉은색
from iris.core.activity_privacy import prepare_chat_text
from iris.core.message_parts import writing_context_snippets
from iris.core.part_contract import IncompleteAppHtmlError, gated_app_part
from iris.core.chat_block_parser import (
    ChatBlockBuffer,
    RenderOpKind,
    parse_chat_segments,
    prose_char_count,
)
from iris.ui.chat.chat_blocks import (
    ToolShellBlock,
    handle_shell_approval_click,
    handle_tool_collapse_click,
)
from iris.ui.chat.chat_renderer import (
    render_iris_message,
    render_tool_shell,
    render_user_message,
)
from iris.ui.chat.transcript_h1 import H1TranscriptHost
from iris.core.message_parts import DiagramPart, TextPart, ToolShellPart
from iris.core.part_contract import parts_from_assistant_payload
from iris.core.part_stream import PartStreamBuffer
from iris.storage.conversations import message_parts as conversation_message_parts
from iris.ui.chat.chat_image_view import (
    attach_image_loader,
    handle_chat_anchor_click,
    prefetch_chat_html_images,
)
from iris.ui.chat.chat_display import (
    TYPING_INTERVAL_MS,
    TYPING_SPEECH_MAX_CHARS_PER_TICK,
    TYPING_SPEECH_MIN_CHARS_PER_SEC,
    assistant_visible_text,
    effective_typing_duration_ms,
    extend_typing_timeline_ms,
    mask_unnecessary_chat_paths,
    normalize_chat_body,
    plain_typing_step,
    scale_typing_duration_ms,
    streaming_segments_html,
    typing_body_to_html,
    typing_target_index,
    visible_typing_text,
)
from iris.ui.chat.message_regions import speaker_prefix_html
from iris.knowledge.wiki_quote import format_quotes_for_model
from iris.ui.chat.composer_attachments import ComposerAttachmentStrip
from iris.ui.chat.composer_plus_menu import ComposerPlusButton, ComposerPlusMenu, ComposerSendButton
from iris.apps.offer import ChatAppOffer, to_app_host_offer
from iris.ui.chat.app_directory_dialog import AppDirectoryDialog
from iris.ui.chat.app_host_bridge import AppHostOffer
from iris.ui.chat.app_mention_popup import AppMentionPopup
from iris.ui.chat.app_offer_link import app_href, parse_app_href
from iris.ui.knowledge.wiki_study_widgets import ComposerWikiQuoteStrip, parse_wiki_quote_from_mime
from iris.ui.chat.model_picker_menu import (
    ModelBrandDialog,
    ModelPickerMenu,
    PickerModel,
    _api_blurb,
    brand_label,
    picker_sort_key,
    picker_tier_color,
    split_picker_groups,
)
from iris.ui.chat.skill_mcp_dialogs import McpDialog, SkillsDialog
from iris.ui.settings.hud_dialog import run_hud_confirm
from iris.ui.shared.theme_tokens import TOKENS
from iris.ui.widgets.context_ring import ContextRingWidget
from iris.ui.widgets.mic_waveform_bar import MicWaveformBar

if TYPE_CHECKING:
    from iris.engine.app_ui import AppUiResourceResolver
    from iris.infrastructure.ollama_client import OllamaModelInfo


class _ModelCombo(QComboBox):
    """네이티브 드롭다운 대신 Iris 모델 피커 팝업을 연다."""

    popup_requested = pyqtSignal()

    def showPopup(self) -> None:  # noqa: N802
        self.popup_requested.emit()

    def show_native_popup(self) -> None:
        super().showPopup()


_IMAGE_FILTER = (
    "Images & Videos (*.png *.jpg *.jpeg *.gif *.webp *.bmp *.mp4 *.webm *.mov);;"
    "All Files (*.*)"
)
_FILE_FILTER = "All Files (*.*)"
_DEFAULT_INPUT_PLACEHOLDER = "Iris에게 메시지를 입력하세요…"
_IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"})
# 입력창 placeholder — 푸른색 유지하되 흐릿하게
_PLACEHOLDER_COLOR = QColor(56, 189, 248, 110)  # neon_blue @ ~43%


def _paste_dir() -> Path:
    d = Path.home() / ".iris-light" / "paste"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _save_clipboard_image(image: QImage) -> str | None:
    if image.isNull():
        return None
    name = f"paste_{time.strftime('%Y%m%d_%H%M%S')}_{os.getpid()}.png"
    path = _paste_dir() / name
    try:
        if image.save(str(path), "PNG"):
            return str(path.resolve())
    except OSError:
        return None
    return None


def _quote_at_ref(ref: str) -> str:
    """공백·드라이브 절대경로는 따옴표로 감싸 파일명이 잘리지 않게 한다."""
    body = (ref or "").strip()
    if body.startswith("@"):
        body = body[1:].strip()
    if len(body) >= 2 and body[0] == body[-1] and body[0] in "\"'":
        body = body[1:-1]
    needs = (
        bool(len(body) >= 2 and body[0].isalpha() and body[1] == ":")
        or any(ch.isspace() for ch in body)
        or "(" in body
        or ")" in body
    )
    if needs:
        return '@"' + body.replace('"', "") + '"'
    return f"@{body}" if body else ""


def _looks_like_path_line(text: str) -> bool:
    """절대경로이고 디스크에 있을 때만. text/plain 문장은 파일이 아니다."""
    t = (text or "").strip().strip('"').strip("'")
    if not t or t.startswith("@"):
        return False
    windows = len(t) >= 3 and t[0].isalpha() and t[1] == ":" and t[2] in "\\/"
    unc = t.startswith("\\\\") or t.startswith("//")
    if not windows and not unc:
        return False
    try:
        return Path(t).exists()
    except OSError:
        return False


def _paths_from_mime(mime) -> list[str]:
    if mime is None:
        return []
    out: list[str] = []
    if mime.hasUrls():
        for url in mime.urls():
            if url.isLocalFile():
                p = url.toLocalFile().strip()
                if p:
                    out.append(p)
    return out


def _uris_from_mime_text(text: str) -> list[str]:
    out: list[str] = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line.startswith("file:"):
            continue
        from PyQt6.QtCore import QUrl

        local = QUrl(line).toLocalFile().strip()
        if local:
            out.append(local)
    return out


def _drop_targets_from_mime(mime, *, text_paths: bool = True) -> list[str]:
    """드롭/붙여넣기 — 로컬 경로 또는 @참조 토큰."""
    paths = _paths_from_mime(mime)
    if paths:
        return paths
    if mime is None:
        return []
    if mime.hasFormat("text/x-iris-ref"):
        try:
            ref = bytes(mime.data("text/x-iris-ref")).decode("utf-8", errors="ignore").strip()
            if ref.startswith("@"):
                token = ref.split()[0]
                return [token] if token else []
        except Exception:
            pass
    if mime.hasFormat("text/uri-list"):
        try:
            raw = bytes(mime.data("text/uri-list")).decode("utf-8", errors="ignore")
            uris = _uris_from_mime_text(raw)
            if uris:
                return uris
        except Exception:
            pass
    if not mime.hasText():
        return []
    text = (mime.text() or "").strip()
    if not text:
        return []
    uris = _uris_from_mime_text(text)
    if uris:
        return uris
    if text.startswith("@"):
        token = text.split()[0]
        return [token] if token else []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("file:"):
            from PyQt6.QtCore import QUrl

            local = QUrl(line).toLocalFile().strip()
            if local:
                return [local]
        if _looks_like_path_line(line) and text_paths:
            return [line]
    return []


def _paths_from_clipboard() -> list[str]:
    """클립보드의 파일 URL 또는 이미지를 로컬 경로 목록으로."""
    cb = QGuiApplication.clipboard()
    if cb is None:
        return []
    mime = cb.mimeData()
    targets = _drop_targets_from_mime(mime, text_paths=False)
    if targets:
        return targets
    img = cb.image()
    if not img.isNull():
        saved = _save_clipboard_image(img)
        return [saved] if saved else []
    if mime is not None and mime.hasImage():
        data = mime.imageData()
        if isinstance(data, QImage) and not data.isNull():
            saved = _save_clipboard_image(data)
            return [saved] if saved else []
    return []


def _mime_has_attachable(mime) -> bool:
    if mime is None:
        return False
    formats: list[str] = []
    try:
        formats = [str(f) for f in mime.formats()]
    except Exception:
        formats = []
    low = [f.lower() for f in formats]
    explorer = any(
        "filename" in f or "cf_hdrop" in f or "shell idlist" in f or f == "text/uri-list"
        for f in low
    )
    if mime.hasUrls() and any(u.isLocalFile() for u in mime.urls()):
        return True
    if explorer or "text/x-iris-ref" in low:
        return True
    # 페이지 드래그(html·chromium taint)는 파일로 보지 않는다.
    if any("chromium" in f or f == "text/html" for f in low):
        return False
    if mime.hasImage():
        return True
    try:
        text = (mime.text() or "").strip() if mime.hasText() else ""
    except Exception:
        text = ""
    return text.startswith("@") or text.startswith("file:")


def _bubble_file_drag(widget: QWidget, active: bool) -> None:
    w: QWidget | None = widget
    while w is not None:
        note = getattr(w, "note_file_drag", None)
        if callable(note):
            note(active)
            return
        w = w.parentWidget()


def _forward_viewport_drag(widget: QWidget, watched: object, event: QEvent) -> bool | None:
    """QTextEdit/QPlainTextEdit 드롭은 viewport가 받는다. 위젯 핸들러로 넘긴다."""
    vp = widget.viewport() if hasattr(widget, "viewport") else None
    if vp is None or watched is not vp:
        return None
    et = event.type()
    if et == QEvent.Type.DragEnter:
        widget.dragEnterEvent(event)  # type: ignore[attr-defined]
        return bool(event.isAccepted())
    if et == QEvent.Type.DragMove:
        widget.dragMoveEvent(event)  # type: ignore[attr-defined]
        return bool(event.isAccepted())
    if et == QEvent.Type.DragLeave:
        widget.dragLeaveEvent(event)  # type: ignore[attr-defined]
        return False
    if et == QEvent.Type.Drop:
        widget.dropEvent(event)  # type: ignore[attr-defined]
        return bool(event.isAccepted())
    return None


class _ChatDropHint(QWidget):
    """채팅 위 드롭 안내. 자식이라 OLE 창은 아니고, 마우스는 통과시킨다."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("ChatDropHint")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAcceptDrops(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setStyleSheet(
            """
            QWidget#ChatDropHint { background: rgba(186, 214, 255, 0.10); border: none; }
            QLabel#ChatDropHintLabel {
                color: #e8eef7;
                font-size: 13px;
                background: transparent;
                border: none;
            }
            """
        )
        lay = QVBoxLayout(self)
        label = QLabel("파일을 여기에 놓아주세요")
        label.setObjectName("ChatDropHintLabel")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        label.setAcceptDrops(False)
        lay.addWidget(label)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802
        if _mime_has_attachable(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            return
        event.ignore()

    def dragMoveEvent(self, event) -> None:  # noqa: N802
        if _mime_has_attachable(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            return
        event.ignore()

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        parent = self.parentWidget()
        note = getattr(parent, "note_file_drag", None)
        if callable(note):
            note(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802
        parent = self.parentWidget()
        paths = _drop_targets_from_mime(event.mimeData())
        note = getattr(parent, "note_file_drag", None)
        if callable(note):
            note(False)
        attach = getattr(parent, "_on_composer_drop_paths", None)
        if paths and callable(attach):
            attach(paths)
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            return
        event.ignore()


class ChatComposerInput(QPlainTextEdit):
    """멀티라인 입력 — 줄바꿈 시 세로 확장, Enter=전송, Shift+Enter=개행 (Cursor 스타일)."""

    files_attached = pyqtSignal(list)
    wiki_quote_pasted = pyqtSignal(object)
    submit_requested = pyqtSignal()

    _MIN_LINES = 1
    _MAX_LINES = 8
    _ICON_PX = 28  # ComposerPlusButton / SendButton 와 동일

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.viewport().installEventFilter(self)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setTabChangesFocus(False)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.document().setDocumentMargin(2)
        self._adjusting_height = False
        self._key_interceptor = None
        self.document().contentsChanged.connect(self._adjust_height)
        self._adjust_height()

    # QLineEdit 호환 — 기존 호출부 유지
    def text(self) -> str:
        return self.toPlainText()

    def setText(self, text: str) -> None:  # noqa: N802
        self.setPlainText(text or "")
        self._adjust_height()
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.setTextCursor(cursor)

    def clear(self) -> None:
        super().clear()
        self._adjust_height()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        interceptor = self._key_interceptor
        if callable(interceptor) and interceptor(event):
            event.accept()
            return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                super().keyPressEvent(event)
                self._adjust_height()
                return
            # Enter alone → send (Cursor composer)
            self.submit_requested.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def _line_height(self) -> int:
        fm = self.fontMetrics()
        return max(fm.height(), fm.lineSpacing())

    def _content_height_px(self) -> int:
        # ponytail: QPlainTextDocumentLayout.size().height()는 픽셀이 아니라 줄 수.
        # 픽셀 높이는 blockBoundingRect 합산이 정답. (천장: 줄 wrap/개행 레이아웃)
        doc = self.document()
        layout = doc.documentLayout()
        if layout is None:
            return self._line_height()
        doc.setTextWidth(max(1, self.viewport().width()))
        total = 0.0
        block = doc.firstBlock()
        while block.isValid():
            total += layout.blockBoundingRect(block).height()
            block = block.next()
        total += 2.0 * float(doc.documentMargin())
        return max(self._line_height(), int(total + 0.5))

    def _adjust_height(self) -> None:
        if self._adjusting_height:
            return
        self._adjusting_height = True
        try:
            line_h = self._line_height()
            doc_h = self._content_height_px()
            # 스타일시트 padding 등 viewport 바깥 여백
            chrome = (
                max(0, self.height() - self.viewport().height())
                if self.viewport().height() > 0
                else 0
            )
            max_h = (
                line_h * self._MAX_LINES
                + int(2 * self.document().documentMargin())
                + 4
                + chrome
            )
            # 한 줄: 아이콘(28px)과 동일 높이 — 같은 가로선
            if doc_h <= line_h + 2:
                new_h = max(self._ICON_PX, line_h + chrome)
            else:
                new_h = max(self._ICON_PX, min(doc_h + 4 + chrome, max_h))
            if self.height() != new_h:
                self.setFixedHeight(new_h)
            self.updateGeometry()
            # 입력 셸 → 바 → 입력 영역까지 레이아웃 무효화 (위로 확장)
            w = self.parentWidget()
            while w is not None:
                w.updateGeometry()
                if w.objectName() == "ChatInputArea" and hasattr(w, "sync_height_to_contents"):
                    w.sync_height_to_contents()
                    break
                w = w.parentWidget()
        finally:
            self._adjusting_height = False

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(super().sizeHint().width(), max(self._ICON_PX, self.height()))

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(60, self._ICON_PX)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self.viewport() is not None:
            self.viewport().setAutoFillBackground(False)
            self.viewport().setStyleSheet("background: transparent; border: none;")
        self._adjust_height()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._adjust_height()

    def paste(self) -> None:
        paths = _paths_from_clipboard()
        if paths:
            self.files_attached.emit(paths)
            return
        cb = QGuiApplication.clipboard()
        if cb is not None:
            quote = parse_wiki_quote_from_mime(cb.mimeData())
            if quote is not None:
                self.wiki_quote_pasted.emit(quote)
                return
        super().paste()

    def canInsertFromMimeData(self, source) -> bool:  # noqa: N802
        if parse_wiki_quote_from_mime(source) is not None:
            return True
        if _mime_has_attachable(source):
            return True
        return super().canInsertFromMimeData(source)

    def insertFromMimeData(self, source) -> None:  # noqa: N802
        quote = parse_wiki_quote_from_mime(source)
        if quote is not None:
            self.wiki_quote_pasted.emit(quote)
            return
        paths = _drop_targets_from_mime(source, text_paths=False)
        if not paths and source is not None and source.hasImage():
            data = source.imageData()
            if isinstance(data, QImage) and not data.isNull():
                saved = _save_clipboard_image(data)
                if saved:
                    paths = [saved]
        if paths:
            self.files_attached.emit(paths)
            return
        super().insertFromMimeData(source)

    def _accept_copy_drag(self, event) -> bool:
        if not _mime_has_attachable(event.mimeData()):
            return False
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()
        return True

    def eventFilter(self, watched: object, event: QEvent) -> bool:  # noqa: N802
        forwarded = _forward_viewport_drag(self, watched, event)
        if forwarded is not None:
            return forwarded
        return super().eventFilter(watched, event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self._accept_copy_drag(event):
            _bubble_file_drag(self, True)
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:
        if self._accept_copy_drag(event):
            _bubble_file_drag(self, True)
            return
        super().dragMoveEvent(event)

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        _bubble_file_drag(self, False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        _bubble_file_drag(self, False)
        mime = event.mimeData()
        paths = _drop_targets_from_mime(mime)
        if not paths and mime is not None and mime.hasImage():
            data = mime.imageData()
            if isinstance(data, QImage) and not data.isNull():
                saved = _save_clipboard_image(data)
                if saved:
                    paths = [saved]
        if paths:
            self.files_attached.emit(paths)
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            return
        super().dropEvent(event)


class _ChatTopFade(QGraphicsEffect):
    """Fade the actual viewport pixels, preserving the transparent background."""

    def draw(self, painter: QPainter) -> None:
        log = self.parent()
        if log.verticalScrollBar().value() <= 0:
            self.drawSource(painter)
            return
        pixmap, offset = self.sourcePixmap(Qt.CoordinateSystem.LogicalCoordinates)
        if pixmap.isNull():
            return
        masked = pixmap.copy()
        mask = QPainter(masked)
        mask.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        # A short transition, independent of line boundaries; no opaque overlay.
        height = min(24, log.verticalScrollBar().value())
        gradient = QLinearGradient(0, -offset.y(), 0, height - offset.y())
        gradient.setColorAt(0, QColor(0, 0, 0, 0))
        gradient.setColorAt(1, QColor(0, 0, 0, 255))
        mask.fillRect(masked.rect(), gradient)
        mask.end()
        painter.drawPixmap(offset, masked)


class ChatLogTextEdit(QTextEdit):
    speaker_clicked = pyqtSignal(str)
    update_action_clicked = pyqtSignal(str)  # apply | later
    iris_agent_update_action_clicked = pyqtSignal(str)  # apply | later
    ollama_login_clicked = pyqtSignal()
    files_attached = pyqtSignal(list)
    scrolled_by_user = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.viewport().installEventFilter(self)
        self._top_fade = _ChatTopFade(self)
        self.viewport().setGraphicsEffect(self._top_fade)
        self.verticalScrollBar().valueChanged.connect(self._top_fade.update)
        self._tool_blocks: dict[str, ToolShellBlock] = {}
        self._error_details: dict[str, str] = {}
        attach_image_loader(self)
        self.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        self.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        from iris.ui.chat.typography import font, manager
        self.setFont(font())
        self.document().setDefaultFont(font())
        manager.changed.connect(self._update_typography)
        self.document().setDocumentMargin(6)
        # HTML insertion / setHtml can reset the document's root margins.
        self.document().contentsChanged.connect(self._apply_reading_measure)
        self._normalizing_heading_fonts = False
        self.document().contentsChanged.connect(self._normalize_heading_fonts)

    def _normalize_heading_fonts(self) -> None:
        if self._normalizing_heading_fonts:
            return
        from iris.ui.chat.typography import normalize_headings
        self._normalizing_heading_fonts = True
        try:
            normalize_headings(self)
        finally:
            self._normalizing_heading_fonts = False

    def _update_typography(self, old, new) -> None:
        from iris.ui.chat.typography import update_document
        update_document(self, old, new)

    def _apply_reading_measure(self) -> None:
        """넓은 창에서도 한 줄이 약 720px를 넘지 않게 좌우 여백을 준다."""
        view_w = max(1, self.viewport().width())
        side = max(12, (view_w - 720) // 2)
        frame = self.document().rootFrame().frameFormat()
        if (int(frame.leftMargin()) == side and int(frame.rightMargin()) == side
                and int(frame.topMargin()) == 28 and int(frame.bottomMargin()) == 8):
            return
        frame.setLeftMargin(float(side))
        frame.setRightMargin(float(side))
        frame.setTopMargin(28)
        frame.setBottomMargin(8)
        self.document().rootFrame().setFrameFormat(frame)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._apply_reading_measure()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self._apply_reading_measure()

    def eventFilter(self, watched: object, event: QEvent) -> bool:  # noqa: N802
        forwarded = _forward_viewport_drag(self, watched, event)
        if forwarded is not None:
            return forwarded
        return super().eventFilter(watched, event)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        super().wheelEvent(event)
        # 픽셀 휠은 스크롤바 actionTriggered를 안 낸다. 출력 중 위치 고정 해제용.
        self.scrolled_by_user.emit()

    def setTextCursor(self, cursor: QTextCursor) -> None:  # noqa: N802
        # Insertion cursors must not pull a read-only transcript to the caret.
        bar = self.verticalScrollBar()
        value = bar.value()
        super().setTextCursor(cursor)
        bar.setValue(min(value, bar.maximum()))

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if _mime_has_attachable(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            _bubble_file_drag(self, True)
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:
        if _mime_has_attachable(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            _bubble_file_drag(self, True)
            return
        super().dragMoveEvent(event)

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        _bubble_file_drag(self, False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        _bubble_file_drag(self, False)
        mime = event.mimeData()
        paths = _drop_targets_from_mime(mime)
        if not paths and mime is not None and mime.hasImage():
            data = mime.imageData()
            if isinstance(data, QImage) and not data.isNull():
                saved = _save_clipboard_image(data)
                if saved:
                    paths = [saved]
        if paths:
            self.files_attached.emit(paths)
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            return
        super().dropEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        # 앵커(도구 접기·재생·링크·파일 chip·citation·복사·이미지)가 항상 우선
        anchor = self.anchorAt(event.pos()) or ""
        if anchor.startswith("iris-error://"):
            detail = self._error_details.get(anchor.removeprefix("iris-error://"), "")
            dialog = QMessageBox(self)
            dialog.setWindowTitle("오류 상세 정보")
            dialog.setText("요청 처리 중 오류가 발생했습니다.")
            dialog.setDetailedText(detail)
            dialog.exec()
            event.accept()
            return
        if anchor.startswith("iris-collapse://"):
            if handle_tool_collapse_click(self, self._tool_blocks, anchor):
                event.accept()
                return
        if anchor.startswith("iris-tts://"):
            self.speaker_clicked.emit(anchor.removeprefix("iris-tts://"))
            event.accept()
            return
        if anchor.startswith("iris-agent-update://"):
            action = anchor.removeprefix("iris-agent-update://").strip().lower()
            if action in ("apply", "later"):
                self.iris_agent_update_action_clicked.emit(action)
            event.accept()
            return
        if anchor.startswith("iris-update://"):
            action = anchor.removeprefix("iris-update://").strip().lower()
            if action in ("apply", "later"):
                self.update_action_clicked.emit(action)
            event.accept()
            return
        if "iris-ollama-login" in anchor:
            # press에서 이미 처리했으면 스킵
            if getattr(self, "_ollama_login_pressed", False):
                self._ollama_login_pressed = False
                event.accept()
                return
            self.ollama_login_clicked.emit()
            event.accept()
            return
        if anchor.startswith("iris-stt://"):
            event.accept()
            return
        if anchor.startswith("iris-diagram://"):
            from iris.ui.chat.diagram_card import parse_diagram_href

            path = parse_diagram_href(anchor)
            panel = self.parent()
            while panel is not None and not hasattr(panel, "show_diagram"):
                panel = panel.parent()
            if path and panel is not None:
                panel.show_diagram(path)
            event.accept()
            return
        if anchor.startswith("iris-app://"):
            offer_id = parse_app_href(anchor)
            panel = self.parent()
            while panel is not None and not hasattr(panel, "reopen_chat_app_offer"):
                panel = panel.parent()
            if offer_id and panel is not None:
                panel.reopen_chat_app_offer(offer_id)
            event.accept()
            return
        if handle_chat_anchor_click(self, anchor):
            event.accept()
            return

        super().mouseReleaseEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        # 로그인 링크는 press에서 처리 — selection 드래그로 release 앵커가 비는 경우 대비
        anchor = self.anchorAt(event.pos()) or ""
        if "iris-ollama-login" in anchor:
            self._ollama_login_pressed = True
            self.ollama_login_clicked.emit()
            event.accept()
            return
        self._ollama_login_pressed = False
        super().mousePressEvent(event)


_HANDLE_H = 10


class _ChatHeightHandle(QWidget):
    """채팅 로그 상단 — 위로 끌면 영역이 커지고, 내리면 원래 크기로."""

    drag_started = pyqtSignal(int)
    dragged = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ChatHeightHandle")
        self.setFixedHeight(_HANDLE_H)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.SizeVerCursor)
        self.setToolTip("드래그하여 채팅 높이 조절")
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._pressing = False
        self._hover = False

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        if not self._pressing:
            self._hover = False
            self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self._pressing = True
        self.grabMouse()
        self.drag_started.emit(int(event.globalPosition().y()))
        self.update()
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if not self._pressing:
            return
        self.dragged.emit(int(event.globalPosition().y()))
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self._pressing = False
        self.releaseMouse()
        self._hover = self.rect().contains(event.pos())
        self.update()
        event.accept()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        color = QColor(TOKENS.neon_cyan if (self._hover or self._pressing) else TOKENS.text_muted)
        color.setAlpha(170 if (self._hover or self._pressing) else 80)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        bar_w = 28
        x = max(0, (self.width() - bar_w) // 2)
        y = max(0, (self.height() - 2) // 2)
        painter.drawRoundedRect(x, y, bar_w, 2, 1, 1)
        painter.end()


class ChatMicButton(QPushButton):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ChatMicButton")
        self.setText("🎤")
        self.setToolTip("마이크 녹음 시작/정지")
        self.setFixedSize(28, 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setCheckable(True)
        self.setStyleSheet(
            """
            QPushButton#ChatMicButton {
                background-color: rgba(15, 23, 42, 0.85);
                color: #e2e8f0;
                border: 1px solid rgba(56, 189, 248, 0.28);
                border-radius: 14px;
                padding: 0;
            }
            QPushButton#ChatMicButton:checked {
                background-color: rgba(127, 29, 29, 0.95);
                border-color: rgba(248, 113, 113, 0.55);
            }
            """
        )


class _ChatInputBar(QWidget):
    """입력칸 — + · 텍스트 · 모델 · 전송을 한 줄(투명 셸) 안에 배치."""

    files_attached = pyqtSignal(list)  # list[str] paths
    wiki_quote_pasted = pyqtSignal(object)
    skill_inserted = pyqtSignal(str)
    mcp_inserted = pyqtSignal(str)
    app_chosen = pyqtSignal(object)
    mic_clicked = pyqtSignal()

    _ICON_PX = 28

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ChatInputBar")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAcceptDrops(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(
            """
            QWidget#ChatInputBar {
                background: transparent;
                border: none;
            }
            """
        )
        row = QHBoxLayout(self)
        row.setContentsMargins(4, 4, 6, 4)
        row.setSpacing(0)

        self._input_shell = QWidget()
        self._input_shell.setObjectName("ChatInputShell")
        self._input_shell.setAcceptDrops(True)
        self._input_shell.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._input_shell.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._input_shell.setStyleSheet(
            """
            QWidget#ChatInputShell {
                background: transparent;
                border: none;
            }
            """
        )
        shell_row = QHBoxLayout(self._input_shell)
        shell_row.setContentsMargins(8, 0, 8, 0)
        shell_row.setSpacing(8)

        self.plus_button = ComposerPlusButton()
        self._plus_menu = ComposerPlusMenu(self)
        self.plus_button.clicked.connect(self._toggle_plus_menu)
        self._wire_plus_menu(self._plus_menu)

        self.input = ChatComposerInput()
        self.input.setObjectName("ChatInput")
        self.input.setPlaceholderText(_DEFAULT_INPUT_PLACEHOLDER)
        self.input.setStyleSheet(
            """
            QPlainTextEdit#ChatInput {
                background: transparent;
                color: #ffffff;
                border: none;
                padding: 0px;
            }
            """
        )
        _ph = self.input.palette()
        _ph.setColor(QPalette.ColorRole.PlaceholderText, _PLACEHOLDER_COLOR)
        self.input.setPalette(_ph)
        self.input.files_attached.connect(self._on_paths_attached)
        self.input.wiki_quote_pasted.connect(self.wiki_quote_pasted.emit)

        self.model_combo = _ModelCombo()
        self.model_combo.setObjectName("ChatModelCombo")
        self.model_combo.setToolTip("Ollama 모델 선택")
        self.model_combo.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.model_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.model_combo.setEditable(False)
        self.model_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.model_combo.addItem("(모델 불러오는 중…)", "")
        self.model_combo.setStyleSheet(
            """
            QComboBox#ChatModelCombo {
                background: transparent;
                color: #ffffff;
                border: none;
                padding: 2px 14px 2px 0px;
                font-size: 11px;
                min-height: 22px;
                text-align: left;
            }
            QComboBox#ChatModelCombo::drop-down {
                border: none;
                background: transparent;
                width: 12px;
                subcontrol-origin: padding;
                subcontrol-position: center right;
            }
            QComboBox#ChatModelCombo::down-arrow {
                width: 8px;
                height: 8px;
            }
            QComboBox#ChatModelCombo QAbstractItemView {
                background-color: rgba(56, 120, 168, 0.55);
                border: none;
                border-top: 1px solid rgba(56, 189, 248, 0.95);
                border-bottom: 1px solid rgba(56, 189, 248, 0.95);
                outline: none;
                padding: 4px 0;
            }
            QComboBox#ChatModelCombo QAbstractItemView::item {
                /* 색은 ForegroundRole(도구/Pro 구분) — 스타일시트 고정색 금지 */
                padding: 6px 10px;
                min-height: 22px;
                background: transparent;
            }
            QComboBox#ChatModelCombo QAbstractItemView::item:selected {
                color: #ffffff;
                background-color: rgba(56, 189, 248, 0.22);
            }
            QComboBox#ChatModelCombo QAbstractItemView::item:hover {
                background-color: rgba(56, 189, 248, 0.14);
            }
            """
        )
        _view = self.model_combo.view()
        if _view is not None:
            pal = _view.palette()
            pal.setColor(QPalette.ColorRole.Text, QColor("#94a3b8"))
            pal.setColor(QPalette.ColorRole.Base, QColor(56, 120, 168, 140))
            pal.setColor(QPalette.ColorRole.Highlight, QColor(56, 189, 248, 56))
            pal.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
            _view.setPalette(pal)
            _view.setFrameShape(QFrame.Shape.NoFrame)

        self.context_ring = ContextRingWidget()
        self.context_ring.setCursor(Qt.CursorShape.PointingHandCursor)
        self.context_ring.setToolTip("컨텍스트 사용량 — 클릭 시 모델 목록")

        # 게이지 + 모델명이 한 덩어리: [●][모델명 ▼] — 폭은 내용에 맞춤
        self._model_shell = QWidget()
        self._model_shell.setObjectName("ChatModelShell")
        self._model_shell.setCursor(Qt.CursorShape.PointingHandCursor)
        self._model_shell.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._model_shell.setStyleSheet(
            """
            QWidget#ChatModelShell {
                background: transparent;
                border: none;
                border-radius: 0px;
            }
            """
        )
        model_row = QHBoxLayout(self._model_shell)
        model_row.setContentsMargins(0, 0, 0, 0)
        model_row.setSpacing(4)
        model_row.addWidget(self.context_ring, 0, Qt.AlignmentFlag.AlignVCenter)
        model_row.addWidget(self.model_combo, 0, Qt.AlignmentFlag.AlignVCenter)
        self._model_shell.installEventFilter(self)
        self.context_ring.installEventFilter(self)

        self.send_button = ComposerSendButton()

        self._right_cluster = QWidget()
        self._right_cluster.setObjectName("ChatInputRightCluster")
        self._right_cluster.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._right_cluster.setStyleSheet(
            "QWidget#ChatInputRightCluster { background: transparent; border: none; }"
        )
        right_row = QHBoxLayout(self._right_cluster)
        right_row.setContentsMargins(0, 0, 0, 0)
        right_row.setSpacing(2)
        right_row.addWidget(self._model_shell, 0, Qt.AlignmentFlag.AlignVCenter)
        right_row.addWidget(self.send_button, 0, Qt.AlignmentFlag.AlignVCenter)

        # + · 텍스트 · (게이지+모델+전송) — 입력 확장 시 버튼은 하단 고정(Cursor/GPT)
        _bottom = Qt.AlignmentFlag.AlignBottom
        shell_row.addWidget(self.plus_button, 0, _bottom)
        shell_row.addWidget(self.input, 1, _bottom)
        shell_row.addWidget(self._right_cluster, 0, _bottom)
        row.addWidget(self._input_shell, 1)
        self.fit_model_picker()
        QTimer.singleShot(0, self.fit_model_picker)

    def fit_model_picker(self) -> None:
        """선택 텍스트 + 게이지 + 화살표에 맞게 모델 박스 폭을 줄이거나 늘린다."""
        text = self.model_combo.currentText() or ""
        fm = self.model_combo.fontMetrics()
        # boundingRect가 horizontalAdvance보다 실제 글리프 폭에 가깝다
        text_w = int(fm.boundingRect(text).width())
        # drop-down(~14) + 좌우 여유 — 끝 글자 잘림 방지
        combo_w = max(32, min(300, text_w + 28))
        self.model_combo.setFixedWidth(combo_w)
        ring_w = max(self.context_ring.width(), 18)
        shell_w = ring_w + 4 + combo_w
        self._model_shell.setFixedSize(QSize(shell_w, self._ICON_PX))
        self._model_shell.updateGeometry()
        self._right_cluster.adjustSize()
        self._right_cluster.updateGeometry()
        self._input_shell.updateGeometry()
        self.updateGeometry()

    def eventFilter(self, watched: object, event: QEvent) -> bool:  # noqa: N802
        # 게이지/셸 클릭도 모델 목록 열기 (콤보 텍스트 영역은 기본 showPopup)
        if event.type() == QEvent.Type.MouseButtonPress and watched in (
            self._model_shell,
            self.context_ring,
        ):
            if self.model_combo.view() is not None and self.model_combo.view().isVisible():
                self.model_combo.hidePopup()
            else:
                self.model_combo.showPopup()
            return True
        return super().eventFilter(watched, event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if _mime_has_attachable(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            _bubble_file_drag(self, True)
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:
        if _mime_has_attachable(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            _bubble_file_drag(self, True)
            return
        super().dragMoveEvent(event)

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        _bubble_file_drag(self, False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        _bubble_file_drag(self, False)
        mime = event.mimeData()
        paths = _drop_targets_from_mime(mime)
        if not paths and mime is not None and mime.hasImage():
            data = mime.imageData()
            if isinstance(data, QImage) and not data.isNull():
                saved = _save_clipboard_image(data)
                if saved:
                    paths = [saved]
        if paths:
            self._on_paths_attached(paths)
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            return
        super().dropEvent(event)

    def _wire_plus_menu(self, menu: ComposerPlusMenu) -> None:
        menu.add_photos.connect(self._pick_photos)
        menu.add_files.connect(self._pick_files)
        menu.add_folder.connect(self._pick_folder)
        menu.skill_chosen.connect(self._on_skill)
        menu.mcp_chosen.connect(self._on_mcp)
        menu.open_apps_panel.connect(self._open_apps_dialog)
        menu.open_skills_panel.connect(self._open_skills_dialog)
        menu.open_mcp_panel.connect(self._open_mcp_dialog)

    def _toggle_plus_menu(self) -> None:
        if self._plus_menu.isVisible():
            self._plus_menu.hide()
            return
        # 열 때마다 스킬/MCP 개수 갱신
        self._plus_menu.deleteLater()
        self._plus_menu = ComposerPlusMenu(self)
        self._wire_plus_menu(self._plus_menu)
        self._plus_menu.popup_above(self.plus_button)

    def _open_apps_dialog(self) -> None:
        QTimer.singleShot(0, self._show_apps_dialog)

    def _show_apps_dialog(self) -> None:
        context = self._input.toPlainText() if self._input is not None else ""
        dlg = AppDirectoryDialog(self.window(), context=context)
        dlg.app_chosen.connect(self.app_chosen.emit)
        dlg.exec()

    def _open_skills_dialog(self) -> None:
        # Popup 포커스 해제 후 다이얼로그 (한 틱 지연)
        QTimer.singleShot(0, self._show_skills_dialog)

    def _show_skills_dialog(self) -> None:
        dlg = SkillsDialog(self.window())
        dlg.skill_chosen.connect(self._on_skill)
        dlg.exec()

    def _open_mcp_dialog(self) -> None:
        QTimer.singleShot(0, self._show_mcp_dialog)

    def _show_mcp_dialog(self) -> None:
        dlg = McpDialog(self.window())
        dlg.mcp_chosen.connect(self._on_mcp)
        dlg.exec()

    def _pick_photos(self) -> None:
        # frameless MainWindow의 modal 자식이면 닫힌 뒤 0xC0000409.
        paths, _ = QFileDialog.getOpenFileNames(
            None,
            "Add Photos & Videos",
            "",
            _IMAGE_FILTER,
        )
        if paths:
            self._on_paths_attached(paths)

    def _pick_files(self) -> None:
        # frameless MainWindow의 modal 자식이면 닫힌 뒤 0xC0000409.
        paths, _ = QFileDialog.getOpenFileNames(
            None,
            "Add Files",
            "",
            _FILE_FILTER,
        )
        if paths:
            self._on_paths_attached(paths)

    def _on_paths_attached(self, paths: list[str]) -> None:
        clean = [str(p).strip() for p in paths if str(p).strip()]
        if not clean:
            return
        self.files_attached.emit(clean)

    def _pick_folder(self) -> None:
        # frameless MainWindow의 modal 자식이면 닫힌 뒤 0xC0000409.
        path = QFileDialog.getExistingDirectory(None, "Add Folder")
        if path:
            self._on_paths_attached([path])

    def _on_skill(self, name: str) -> None:
        token = f"/{name} "
        cur = self.input.text()
        sep = "" if not cur or cur.endswith(" ") else " "
        self.input.setText(cur + sep + token)
        self.input.setFocus()
        self.skill_inserted.emit(name)

    def _on_mcp(self, name: str) -> None:
        token = f"@mcp:{name} "
        cur = self.input.text()
        sep = "" if not cur or cur.endswith(" ") else " "
        self.input.setText(cur + sep + token)
        self.input.setFocus()
        self.mcp_inserted.emit(name)


class _ChatInputArea(QWidget):
    """입력칸 + 하단 마이크 주파수 바."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ChatInputArea")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAcceptDrops(True)
        self.setStyleSheet(
            """
            QWidget#ChatInputArea {
                background: transparent;
                border: none;
            }
            """
        )
        col = QVBoxLayout(self)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)

        self.attachment_strip = ComposerAttachmentStrip()
        self.wiki_quote_strip = ComposerWikiQuoteStrip()
        self.attach_notice = QLabel()
        self.attach_notice.setObjectName("ComposerAttachNotice")
        self.attach_notice.setWordWrap(True)
        self.attach_notice.hide()
        self.attach_notice.setStyleSheet(
            "color: #f5b4b4; font-size: 11px; background: transparent; border: none; padding: 0 8px 4px 8px;"
        )
        self.input_bar = _ChatInputBar()
        self.waveform = MicWaveformBar()
        self.waveform.setStyleSheet(
            """
            MicWaveformBar {
                background: transparent;
                border: none;
            }
            """
        )

        col.addWidget(self.wiki_quote_strip)
        col.addWidget(self.attachment_strip)
        col.addWidget(self.attach_notice)
        col.addWidget(self.input_bar)
        col.addWidget(self.waveform)

        # Fixed: 입력 줄 수에 따라 높이만 바뀌고, 로그가 남는 세로 공간을 먹음
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.sync_height_to_contents()

    def sync_height_to_contents(self) -> None:
        # ponytail: input_bar.height()는 레이아웃이 늘린 값일 수 있어 쓰면 안 됨.
        # 입력 위젯 실측 + 바 마진(상하 4) + 파형 min.
        inp_h = max(self.input_bar.input.height(), self.input_bar.input.sizeHint().height())
        bar_h = inp_h + 8
        strip_h = self.attachment_strip.sizeHint().height() if self.attachment_strip.isVisible() else 0
        quote_h = self.wiki_quote_strip.sizeHint().height() if self.wiki_quote_strip.isVisible() else 0
        notice_h = self.attach_notice.sizeHint().height() if self.attach_notice.isVisible() else 0
        need = bar_h + strip_h + quote_h + notice_h + self.waveform.minimumHeight()
        if self.height() != need or self.minimumHeight() != need:
            self.setFixedHeight(need)
        self.updateGeometry()

    def sizeHint(self) -> QSize:  # noqa: N802
        inp_h = max(self.input_bar.input.height(), self.input_bar.input.sizeHint().height())
        notice_h = self.attach_notice.sizeHint().height() if self.attach_notice.isVisible() else 0
        return QSize(200, inp_h + 8 + notice_h + self.waveform.minimumHeight())

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if _mime_has_attachable(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            _bubble_file_drag(self, True)
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:
        if _mime_has_attachable(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            _bubble_file_drag(self, True)
            return
        super().dragMoveEvent(event)

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        _bubble_file_drag(self, False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        _bubble_file_drag(self, False)
        mime = event.mimeData()
        paths = _drop_targets_from_mime(mime)
        if not paths and mime is not None and mime.hasImage():
            data = mime.imageData()
            if isinstance(data, QImage) and not data.isNull():
                saved = _save_clipboard_image(data)
                if saved:
                    paths = [saved]
        if paths:
            self.input_bar._on_paths_attached(paths)
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            return
        super().dropEvent(event)


# Cap on ChatPanel._chat_app_offers; oldest offer_id is dropped first.
MAX_CHAT_APP_OFFERS = 32


class ChatPanel(QWidget):
    send_clicked = pyqtSignal(str, list)
    stop_clicked = pyqtSignal()
    # 타이핑 효과가 끝났을 때 — 정지 버튼(presenting) 해제용
    typing_finished = pyqtSignal()
    model_changed = pyqtSignal(str)
    # 모델 피커 별 토글 — MainWindow가 DB에 반영 후 set_model_favorites로 다시 맞춤
    model_favorite_toggled = pyqtSignal(str)
    files_attached = pyqtSignal(list)
    skill_inserted = pyqtSignal(str)
    mcp_inserted = pyqtSignal(str)
    mic_clicked = pyqtSignal()
    speaker_clicked = pyqtSignal(str)
    update_action_clicked = pyqtSignal(str)
    iris_agent_update_action_clicked = pyqtSignal(str)
    ollama_login_clicked = pyqtSignal()
    # 입력창에 뭔가 쓰기 시작했다 — 보내기 전에 준비할 일(임베딩 모델 깨우기)용
    composing = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("ChatPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAcceptDrops(True)
        self._model_favorites: set[str] = set()
        self._generating = False
        # LLM 생성 종료 후에도 타이핑 중이면 정지 버튼 유지 (TTS만으로는 유지하지 않음)
        self._presenting = False
        self._orb_visualizer = None
        self._workspace_root = ""
        self._log = ChatLogTextEdit()
        self._log.setObjectName("ChatLog")
        self._log.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._log.setReadOnly(True)
        self._log.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            | Qt.TextInteractionFlag.TextSelectableByKeyboard
            | Qt.TextInteractionFlag.LinksAccessibleByMouse
        )
        self._log.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        # Keep the thumb usable even under the global hidden-scrollbar theme
        # and the companion's transparent stylesheet.
        self._log.verticalScrollBar().setStyleSheet("""
            QScrollBar:vertical {
                background: transparent; width: 8px; margin: 0;
                min-height: 0; max-height: 16777215px;
            }
            QScrollBar::handle:vertical {
                background: transparent; min-height: 28px; border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover { background: transparent; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
        """)
        self._log.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        transparent = QColor(0, 0, 0, 0)
        log_pal = self._log.palette()
        log_pal.setColor(QPalette.ColorRole.Base, transparent)
        log_pal.setColor(QPalette.ColorRole.Window, transparent)
        # 드래그 선택 시 OS 강조색(불투명·과도하게 튀는 사각형) 대신 테마에 맞는
        # 은은한 톤을 사용 — 실제 선택된 글자 영역만 자연스럽게 강조되어 보인다.
        log_pal.setColor(QPalette.ColorRole.Highlight, QColor(TOKENS.chat_selection_bg))
        log_pal.setColor(QPalette.ColorRole.HighlightedText, QColor(TOKENS.chat_selection_fg))
        self._log.setPalette(log_pal)
        # 첫 글자(Iris의 I, 한글 자모 가로획)가 좌측 가장자리에서 잘리지 않게
        # 문서 자체 여백도 확보한다. HTML inline 앞부분은 stylesheet padding만으로는
        # 플랫폼별 클리핑이 남을 수 있다.
        self._log.setMinimumHeight(80)
        self._log.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        self._apply_log_fill()
        self._typing_timer = QTimer(self)
        self._typing_timer.setInterval(plain_typing_step()[0])
        self._typing_timer.timeout.connect(self._type_next_chunk)
        self._typing_text = ""
        self._typing_index = 0
        # Raw chars of `_typing_text` already pushed to H1 PartStream (drip cursor).
        self._typing_h1_pushed = 0
        self._typing_speech_sync = False
        self._typing_speech_duration_ms: float | None = None
        self._typing_speech_start: float | None = None
        self._stream_active = False
        self._stream_who = "Iris"
        # ponytail: (who, body, msg_id) — plain stream end while H1 drip still running.
        self._pending_stream_land: tuple[str, str, str] | None = None
        self._stream_block_start: int | None = None
        self._typing_body_start: int | None = None
        self._typing_render_markdown = False
        # 사용자가 이전 메시지를 읽는 동안에는 출력이 늘어나도 위치를 유지한다.
        self._scroll_user_hold = False
        self._scroll_follow_tail = True
        self._scroll_hold_value: int | None = None
        self._scroll_programmatic = 0
        self._applying_held_scroll = False
        # ponytail: speech_sync=True인데도 TTS 재생 시작 타이밍까지 타이핑이 자동으로 시작되면
        # "TTS 완성 후 텍스트 표시" 요구사항이 깨진다.
        self._typing_wait_for_tts_completion = False
        self._user_listening_active = False
        self._stt_pending = False
        self._stt_pending_msg_id = ""
        self._notice_seq = 0
        self._tts_texts: dict[str, str] = {}
        self._tts_seq = 0
        self._last_tts_id = ""
        # 답변 id → 원본 마크다운 (TTS와 동일 본문)
        self._message_bodies: dict[str, str] = {}
        # offer_id → ChatAppOffer (다시 보기). Insertion order = oldest→newest.
        self._chat_app_offers: dict[str, ChatAppOffer] = {}
        self._active_chat_app_offer_id = ""
        # 타이핑·스트리밍 답변은 시작 시 id를 미리 잡아 두고 본문 확정 때 쓴다
        self._pending_iris_msg_id = ""
        self._extra_h = 0
        self._rest_h = 0
        self._drag_y0: int | None = None
        self._drag_extra0 = 0
        self._above_snap: list[tuple[QWidget, int, int, int]] = []
        self._tool_seq = 0
        self._block_buffer = ChatBlockBuffer()
        self._part_stream_buf: PartStreamBuffer | None = None
        self._input_area = _ChatInputArea()
        self._input = self._input_area.input_bar.input
        self._model_combo = self._input_area.input_bar.model_combo
        self._context_ring = self._input_area.input_bar.context_ring
        self._waveform = self._input_area.waveform
        self._context_limit = 128_000
        self._context_used = 0
        self._model_guard_prev_index = 0
        self._model_guard_silent = False
        self._picker_models: list[PickerModel] = []
        self._model_favorites: set[str] = set()
        self._model_picker_menu: ModelPickerMenu | None = None
        self._input.submit_requested.connect(self._on_submit_or_stop)
        self._input.textChanged.connect(self._on_input_changed)
        self._input_area.input_bar.send_button.clicked.connect(self._on_submit_or_stop)
        self._model_combo.currentIndexChanged.connect(self._on_model_index_changed)
        self._model_combo.popup_requested.connect(self._open_model_picker_menu)
        bar = self._input_area.input_bar
        bar.files_attached.connect(self._on_composer_drop_paths)
        bar.skill_inserted.connect(self.skill_inserted.emit)
        bar.mcp_inserted.connect(self.mcp_inserted.emit)
        bar.app_chosen.connect(self._open_directory_app)
        self._app_mention_popup = AppMentionPopup(self)
        self._app_mention_popup.chosen.connect(self._on_app_mention_chosen)
        self._input._key_interceptor = self._app_mention_popup.handle_key
        self._app_directory = None
        self._input_area.attachment_strip.changed.connect(self._on_input_changed)
        self._input_area.wiki_quote_strip.changed.connect(self._on_input_changed)
        bar.wiki_quote_pasted.connect(self._on_wiki_quote_pasted)
        self._log.speaker_clicked.connect(self.speaker_clicked.emit)
        self._log.update_action_clicked.connect(self.update_action_clicked.emit)
        self._log.iris_agent_update_action_clicked.connect(
            self.iris_agent_update_action_clicked.emit
        )
        self._log.ollama_login_clicked.connect(self.ollama_login_clicked.emit)
        self._log.files_attached.connect(self._on_composer_drop_paths)
        # Legacy `_log` scroll wiring kept harmless (widget hidden); H1 owns hold/follow.
        self._log.scrolled_by_user.connect(self._note_user_log_scroll)
        self._log.verticalScrollBar().actionTriggered.connect(self._on_log_scroll_action)
        self._log.verticalScrollBar().sliderMoved.connect(self._on_log_slider_moved)
        self._log.verticalScrollBar().rangeChanged.connect(self._reapply_held_log_scroll)

        # T9: H1 is the primary expanding transcript. Legacy `_log` stays hidden
        # for reopen-note helpers; TTS click/status bridge on H1 (T10).
        self._transcript_h1 = H1TranscriptHost(self)
        self._transcript_h1.diagram_open_requested.connect(self._on_h1_diagram_open)
        self._transcript_h1.speaker_clicked.connect(self.speaker_clicked.emit)
        self._transcript_h1.update_action_clicked.connect(self.update_action_clicked.emit)
        self._transcript_h1.iris_agent_update_action_clicked.connect(
            self.iris_agent_update_action_clicked.emit
        )
        self._transcript_h1.ollama_login_clicked.connect(self.ollama_login_clicked.emit)
        self._transcript_h1.shell_approval_clicked.connect(self._on_h1_shell_approval)
        self._transcript_h1.scrolled_by_user.connect(self._note_user_log_scroll)
        self._transcript_h1.setMinimumHeight(80)
        self._shell_tool_blocks: dict[str, ToolShellBlock] = {}

        self._height_handle = _ChatHeightHandle()
        self._height_handle.drag_started.connect(self._begin_height_drag)
        self._height_handle.dragged.connect(self._on_height_drag)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._height_handle, 0)
        root.addWidget(self._transcript_h1, 1)
        # Deprecated visible path — keep instance for note/TTS helpers, not in stretch.
        self._log.setParent(self)
        self._log.hide()
        root.addSpacing(8)
        root.addWidget(self._input_area, 0)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(self._natural_min_height())
        self._drop_hint = _ChatDropHint(self)
        self._drop_hint.hide()
        self._drop_hint_gen = 0

    def transcript(self) -> H1TranscriptHost:
        """H1 Transcript API host (primary chat log).

        Canonical parts path: begin_transcript_stream / push_transcript_chunk
        (PartStreamBuffer → host apply_part_events) and append_turn /
        load_transcript_messages for finished turns. Legacy `_log` is hidden.
        """
        return self._transcript_h1

    def _on_h1_diagram_open(self, html_path: str) -> None:
        self.show_diagram(str(html_path or ""))

    def _role_for_who(self, who: str) -> str:
        return "user" if who.strip().lower() in ("you", "user") else "assistant"

    def _land_turn_on_h1(
        self,
        who: str,
        text: str,
        *,
        msg_id: str = "",
        re_render: bool = True,
        scroll: bool = True,
    ) -> str:
        """Finished user/assistant turn → typed parts on H1 (primary surface)."""
        body = normalize_chat_body(who, prepare_chat_text(text))
        if not body:
            return ""
        role = self._role_for_who(who)
        if role == "assistant" and not assistant_visible_text(body, streaming=False).strip():
            return ""
        mid = str(msg_id or "").strip()
        if role == "assistant":
            if not mid:
                mid = self._allocate_message_id()
            # Display text masks private paths (same as old QTextEdit path).
            visible = assistant_visible_text(body, streaming=False)
            parts = parts_from_assistant_payload(text=visible)
            self._store_message_body(mid, body)
        else:
            parts = [TextPart(markdown=mask_unnecessary_chat_paths(body))]
        self.transcript().append_turn(role, parts, msg_id=mid, re_render=re_render)
        if scroll:
            self._scroll_log_to_bottom(deferred=True)
        return mid

    def load_transcript_messages(self, messages) -> None:
        """Clear H1 host then append each message's parts (history/demo path)."""
        host = self.transcript()
        host.clear()
        for msg in messages or ():
            role = getattr(msg, "role", "") or ""
            mid = getattr(msg, "id", "") or ""
            host.append_turn(
                str(role),
                conversation_message_parts(msg),
                msg_id=str(mid),
                re_render=False,
            )
        if messages:
            host._render()

    def begin_transcript_stream(self, role: str = "assistant", msg_id: str = "") -> None:
        """Start H1 part stream (canonical parts path). Does not touch `_log`."""
        self._part_stream_buf = PartStreamBuffer()
        self.transcript().begin_part_stream(role=role, msg_id=msg_id)

    def push_transcript_chunk(self, chunk: str) -> None:
        """Adapter: str content_chunk → PartStreamEvent → H1 cards."""
        buf = getattr(self, "_part_stream_buf", None)
        if buf is None:
            self.begin_transcript_stream()
            buf = self._part_stream_buf
        assert isinstance(buf, PartStreamBuffer)
        events = buf.push(chunk)
        self.transcript().apply_part_events(events)
        self._scroll_log_to_bottom(deferred=True)

    def finish_transcript_stream(self) -> None:
        """Close open parts (incomplete fence → code) on the H1 host."""
        buf = getattr(self, "_part_stream_buf", None)
        if buf is None:
            return
        assert isinstance(buf, PartStreamBuffer)
        events = buf.finish()
        self.transcript().apply_part_events(events)
        self._scroll_log_to_bottom(deferred=True)

    def writing_context_for_next_turn(self, msg_id: str = "") -> str:
        """Edited WritingPart snippets from the H1 host (next prompt injection)."""
        host = self.transcript()
        if msg_id:
            return writing_context_snippets(host.parts_for_message(str(msg_id)))
        parts: list = []
        for turn in host._turns:
            parts.extend(turn.parts)
        return writing_context_snippets(parts)

    def land_code_run(
        self,
        source: str,
        *,
        language: str = "python",
        msg_id: str = "",
    ) -> dict:
        """T7: run chat_code_exec and append ExecutionPart/ImagePart on H1 turn."""
        from iris.ui.chat.transcript_run import land_code_run_on_transcript

        return land_code_run_on_transcript(
            self.transcript(),
            source,
            language=language,
            msg_id=msg_id,
        )

    def drain_code_runs(self, *, timeout_ms: int = 5000) -> list:
        """Drain Code card Run clicks from the H1 JS queue and land each."""
        return self.transcript().take_code_run_requests(timeout_ms=timeout_ms)

    def note_file_drag(self, active: bool, *, force: bool = False) -> None:
        """드래그 중 채팅을 살짝 밝히고, 벗어나거나 놓으면 안내를 끈다."""
        if active and not force and not self.rect().contains(self.mapFromGlobal(QCursor.pos())):
            active = False
        if active:
            self._drop_hint_gen += 1
            self._drop_hint.setGeometry(self.rect())
            self._drop_hint.raise_()
            self._drop_hint.show()
            return
        gen = self._drop_hint_gen
        QTimer.singleShot(50, lambda g=gen: self._hide_drop_hint(g))

    def _hide_drop_hint(self, gen: int) -> None:
        if gen == self._drop_hint_gen:
            self._drop_hint.hide()

    def show_attach_notice(self, text: str) -> None:
        label = self._input_area.attach_notice
        label.setText(text)
        label.setVisible(bool(text))
        self._input_area.sync_height_to_contents()
        if text:
            QTimer.singleShot(4500, lambda t=text: self._clear_attach_notice(t))

    def _clear_attach_notice(self, expected: str) -> None:
        label = self._input_area.attach_notice
        if label.text() == expected:
            label.clear()
            label.hide()
            self._input_area.sync_height_to_contents()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if _mime_has_attachable(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            self.note_file_drag(True, force=True)
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:
        if _mime_has_attachable(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            self.note_file_drag(True, force=True)
            return
        super().dragMoveEvent(event)

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        self.note_file_drag(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        self.note_file_drag(False)
        mime = event.mimeData()
        paths = _drop_targets_from_mime(mime)
        if not paths and mime is not None and mime.hasImage():
            data = mime.imageData()
            if isinstance(data, QImage) and not data.isNull():
                saved = _save_clipboard_image(data)
                if saved:
                    paths = [saved]
        if paths:
            self._on_composer_drop_paths(paths)
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            return
        super().dropEvent(event)

    def attach_drop_paths(self, paths: list[str]) -> None:
        """창 전역 드롭 등 — 파일/폴더를 컴포저 칩으로 첨부."""
        self._on_composer_drop_paths(paths)

    @property
    def waveform(self) -> MicWaveformBar:
        """하단 마이크 파형 바 (기동 연출 등)."""
        return self._waveform

    def set_workspace_root(self, root: str) -> None:
        """IDE Companion 워크스페이스 — 드롭 @참조 상대경로 변환."""
        self._workspace_root = (root or "").strip()
        self._input_area.attachment_strip.set_workspace_root(self._workspace_root)

    def _path_to_at_ref(self, raw: str) -> str:
        token = (raw or "").strip()
        if not token:
            return ""
        if token.startswith("@"):
            return token.split()[0]
        try:
            path = Path(token).expanduser()
            if not path.is_absolute():
                path = path.resolve()
            else:
                path = path.resolve()
        except OSError:
            return f"@{token.replace(chr(92), '/')}"
        ws = (self._workspace_root or "").strip()
        if ws:
            try:
                rel = path.relative_to(Path(ws).expanduser().resolve())
                if rel.parts and rel != Path("."):
                    return f"@{rel.as_posix()}"
            except ValueError:
                pass
        return f"@{path.as_posix()}"

    def _on_composer_drop_paths(self, paths: list[str]) -> None:
        """파일 선택·드롭 공통 — normalize → validate → 칩. 메시지는 보내지 않는다."""
        from iris.ui.chat.composer_attachments import attachment_filename, validate_files
        from iris.ui.window.file_drop import log_drag_line

        clean, errors = validate_files(list(paths or []))
        from iris.runtime.attachment_context import trace
        trace("selection", paths=clean, errors=len(errors))
        log_drag_line(f"normalized_paths={clean}")
        for item in clean:
            log_drag_line(f"filename={attachment_filename(item)}")
        log_drag_line("attach_start")
        if errors:
            self.show_attach_notice("\n".join(errors))
        elif self._input_area.attach_notice.isVisible():
            self._clear_attach_notice(self._input_area.attach_notice.text())
        if not clean:
            if errors:
                log_drag_line("[ERROR] stage=validate")
                log_drag_line(f"[ERROR] reason={errors[0]}")
            return
        chips: list[str] = []
        for item in clean:
            if item.startswith("@"):
                chips.append(item.split()[0])
                continue
            # Preserve the host path internally. A display @reference is not file data.
            chips.append(item)
        if chips:
            self._input_area.attachment_strip.add_paths(chips)
            log_drag_line("attach_success")
        self.files_attached.emit(clean)
        self._on_input_changed()

    def current_model(self) -> str:
        """런타임 모델 id. 상태 문구(빈 data)는 모델명이 아니다."""
        data = self._model_combo.currentData()
        if isinstance(data, str) and data.strip():
            return data.strip()
        # ponytail: set_model_status가 라벨만 바꿀 때 text를 모델로 쓰면
        # Hermes X-Hermes-Model 헤더가 latin-1로 터진다. data 없으면 미선택.
        return ""

    def current_supports_tools(self) -> bool:
        """현재 콤보 선택이 도구 호출을 지원하는지. 없으면 True."""
        idx = self._model_combo.currentIndex()
        if idx < 0:
            return True
        value = self._model_combo.itemData(idx, _ROLE_SUPPORTS_TOOLS)
        if value is None:
            return True
        return bool(value)

    def current_input_text(self) -> str:
        return self._input.text()

    def set_input_text(self, text: str) -> None:
        self._input.setText(text)
        self._input.setFocus()

    def insert_input_text(self, text: str, *, separator: str = " ") -> None:
        extra = (text or "").strip()
        if not extra:
            return
        cur = self._input.text().rstrip()
        if cur:
            self._input.setText(f"{cur}{separator}{extra}")
        else:
            self._input.setText(extra)
        self._input.setFocus()

    def submit_input(self) -> None:
        """입력창 텍스트를 그대로 전송 (STT 자동전송용)."""
        self._emit_send()

    def _allocate_message_id(self) -> str:
        """답변 시작 시점에 id를 잡는다 — 시작 앵커를 화자 이름에 심기 위해."""
        self._tts_seq += 1
        return f"m{self._tts_seq}"

    def _store_message_body(self, msg_id: str, text: str) -> None:
        body = (text or "").strip()
        self._tts_texts[msg_id] = body
        self._message_bodies[msg_id] = body
        self._last_tts_id = msg_id

    def register_tts_message(self, text: str) -> str:
        """답변별 메시지 id 등록 — TTS가 같은 원본 본문을 쓴다."""
        msg_id = self._allocate_message_id()
        self._store_message_body(msg_id, text)
        return msg_id

    def message_body(self, msg_id: str) -> str:
        """답변 원본 마크다운."""
        key = (msg_id or "").strip()
        if key in ("", "last"):
            key = self._last_tts_id
        return self._message_bodies.get(key, "")

    def _begin_iris_prefix(self, cursor: QTextCursor, who: str) -> str:
        """`Iris: ` 접두사 + 답변 시작 앵커. 사용자 메시지는 앵커 없이."""
        msg_id = self._allocate_message_id() if who.strip().lower() == "iris" else ""
        cursor.insertHtml(speaker_prefix_html(who, msg_id))
        return msg_id

    def _take_pending_iris_id(self) -> str:
        msg_id = self._pending_iris_msg_id or self._allocate_message_id()
        self._pending_iris_msg_id = ""
        return msg_id

    def _insert_iris_body(self, cursor: QTextCursor, body: str, msg_id: str) -> str:
        """Iris 답변 — 화면은 요약 정책, 저장 본문은 원문."""
        visible = assistant_visible_text(body, streaming=False)
        html_body = render_iris_message(visible) if visible.strip() else ""
        if html_body:
            prefetch_chat_html_images(self._log, html_body)
            cursor.insertHtml(html_body)
        self._store_message_body(msg_id, body)
        # QTextCursor.insertHtml(<p>...) merges its first paragraph with the
        # current block. Create the control row explicitly, outside body markup.
        from PyQt6.QtGui import QTextCharFormat

        cursor.insertBlock()
        cursor.setCharFormat(QTextCharFormat())
        cursor.insertHtml(self._speaker_link_html(msg_id))
        return msg_id

    # ── 채팅 높이 드래그 ───────────────────────────────────────────────
    def _natural_min_height(self) -> int:
        host_min = max(80, int(self._transcript_h1.minimumHeight() or 80))
        return (
            _HANDLE_H
            + host_min
            + self._input_area.minimumHeight()
            + 8
        )

    def _apply_log_fill(self) -> None:
        """로그·패널은 항상 투명. 입력창·메시지 칩 배경은 각자의 스타일을 유지한다."""
        self._log.setStyleSheet(
            f"""
            QTextEdit#ChatLog {{
                background: transparent;
                border: none;
                color: {TOKENS.chat_body};
                padding: 12px 16px;
                selection-background-color: {TOKENS.chat_selection_bg};
                selection-color: {TOKENS.chat_selection_fg};
            }}
            """
        )
        bg = QColor(0, 0, 0, 0)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAutoFillBackground(False)
        pal = self.palette()
        pal.setColor(QPalette.ColorRole.Window, bg)
        pal.setColor(QPalette.ColorRole.Base, bg)
        self.setPalette(pal)
        self._log.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        log_pal = self._log.palette()
        log_pal.setColor(QPalette.ColorRole.Base, bg)
        log_pal.setColor(QPalette.ColorRole.Window, bg)
        self._log.setPalette(log_pal)

    def _widgets_above(self) -> list[QWidget]:
        parent = self.parentWidget()
        layout = parent.layout() if parent is not None else None
        if layout is None:
            return []
        idx = layout.indexOf(self)
        if idx <= 0:
            return []
        out: list[QWidget] = []
        for i in range(idx):
            item = layout.itemAt(i)
            widget = item.widget() if item is not None else None
            if widget is not None:
                out.append(widget)
        return out

    def _max_extra(self) -> int:
        if self._above_snap:
            stealable = sum(height for _, height, _, _ in self._above_snap)
        else:
            stealable = sum(widget.height() for widget in self._widgets_above())
        # Keep the layout gaps visible even when a section reaches zero height;
        # hiding it removes a whole gap in one frame during a continuous drag.
        return max(0, stealable)

    def _ensure_height_snap(self) -> None:
        if self._above_snap:
            return
        self._rest_h = max(1, self.height() - self._extra_h)
        self._above_snap = [
            (widget, widget.height(), widget.minimumHeight(), widget.maximumHeight())
            for widget in self._widgets_above()
        ]

    def _restore_above(self) -> None:
        for widget, _rest, omin, omax in self._above_snap:
            widget.setMinimumHeight(omin)
            widget.setMaximumHeight(omax)
            widget.show()

    def _begin_height_drag(self, global_y: int) -> None:
        self._drag_y0 = global_y
        self._drag_extra0 = self._extra_h
        self._ensure_height_snap()

    def reset_height_expansion(self) -> None:
        """Restore constraints before moving the chat to another workspace."""
        self._apply_chat_extra(0)
        self._drag_y0 = None
        self._drag_extra0 = 0
        self._above_snap = []

    def _on_height_drag(self, global_y: int) -> None:
        if self._drag_y0 is None:
            return
        extra = self._drag_extra0 + (self._drag_y0 - global_y)
        self._apply_chat_extra(extra)

    def _activate_parent(self) -> None:
        parent = self.parentWidget()
        layout = parent.layout() if parent is not None else None
        if layout is not None:
            layout.activate()
        self.update()

    def _apply_chat_extra(self, extra: int) -> None:
        if extra > 0:
            self._ensure_height_snap()
        extra = max(0, min(int(extra), self._max_extra()))
        if extra == self._extra_h:
            return
        self._extra_h = extra
        if extra <= 0:
            self._restore_above()
            self._above_snap = []
            self.setMinimumHeight(self._natural_min_height())
            self._activate_parent()
            self._sync_orb_fade()
            return
        remaining = extra
        for widget, rest, _omin, _omax in self._above_snap:
            take = min(remaining, max(0, rest))
            new_h = max(0, rest - take)
            # Fixed-policy widgets (IDE orb/activity) otherwise collapse to their
            # sizeHint, often zero, as soon as their minimum is released.
            widget.setFixedHeight(new_h)
            widget.show()
            remaining -= take
        self.setMinimumHeight(max(self._natural_min_height(), self._rest_h + extra))
        self._activate_parent()
        self._sync_orb_fade()

    def _sync_orb_fade(self) -> None:
        """채팅 상단을 구체 페이드 경계로. 단색 스크림은 그리지 않는다."""
        window = self.window()
        viz = self._orb_visualizer or getattr(window, "_viz", None)
        core = getattr(viz, "particle_core", None)
        particle = core() if callable(core) else viz
        if particle is None or not hasattr(particle, "set_chat_fade_y"):
            return
        if self._extra_h <= 0:
            particle.set_chat_fade_y(None)
            return
        top = self.mapToGlobal(self.rect().topLeft())
        local = viz.mapFromGlobal(top)
        particle.set_chat_fade_y(float(local.y()))

    def _is_fully_expanded(self) -> bool:
        return self._extra_h > 0 and self._extra_h >= self._max_extra()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        hint = getattr(self, "_drop_hint", None)
        if hint is not None and hint.isVisible():
            hint.setGeometry(self.rect())
        if self._extra_h > 0:
            cap = self._max_extra()
            if self._extra_h > cap:
                self._apply_chat_extra(cap)
        self._sync_diagram_card_height()
        self._sync_app_host_card_height()
        self._sync_orb_fade()

    def get_tts_text(self, token: str) -> str:
        key = (token or "").strip()
        if key in ("", "last"):
            key = self._last_tts_id
        return self._tts_texts.get(key, "")

    def set_speaker_status(self, msg_id: str, status: str) -> None:
        """답변 TTS 링크 상태(이모지 없이 텍스트만). H1 primary; `_log` leftover ignored."""
        labels = {
            "idle": "[재생]",
            "busy": "[생성중]",
            "playing": "[재생중]",
            "error": "[오류]",
        }
        label = labels.get(status, "[재생]")
        target = (msg_id or "").strip() or self._last_tts_id
        if not target:
            return
        self._transcript_h1.set_speaker_status(target, label)

    def _speaker_link_html(self, msg_id: str) -> str:
        return (
            f'<p><a href="iris-tts://{html.escape(msg_id)}" '
            f'style="color:#7dd3fc;text-decoration:none;">[재생]</a></p>'
        )

    def _next_notice_id(self, kind: str) -> str:
        self._notice_seq += 1
        slug = (kind or "note").strip() or "note"
        return f"notice-{slug}-{self._notice_seq}"

    def _land_notice(self, notice) -> str:
        """System notice → H1 TextPart (notice- msg_id skips TTS). Never ghost `_log`."""
        from iris.ui.chat.chat_notices import notice_markdown, notice_role

        mid = self._next_notice_id(getattr(notice, "kind", "note"))
        md = notice_markdown(notice)
        self.transcript().append_turn(
            notice_role(getattr(notice, "kind", "")),
            [TextPart(markdown=md)],
            msg_id=mid,
        )
        return mid

    def _strip_h1_action_links(self, href_prefix: str) -> None:
        from dataclasses import replace as dc_replace

        from iris.ui.chat.chat_notices import strip_action_links

        host = self.transcript()
        prefix = (href_prefix or "").strip()
        if not prefix:
            return
        changed = False
        new_turns = []
        for turn in host._turns:
            new_parts = []
            part_changed = False
            for part in turn.parts:
                if isinstance(part, TextPart) and prefix in (part.markdown or ""):
                    stripped = strip_action_links(part.markdown or "", prefix)
                    if stripped != (part.markdown or ""):
                        new_parts.append(TextPart(markdown=stripped))
                        part_changed = True
                    else:
                        new_parts.append(part)
                else:
                    new_parts.append(part)
            if part_changed:
                new_turns.append(dc_replace(turn, parts=tuple(new_parts)))
                changed = True
            else:
                new_turns.append(turn)
        if changed:
            host._turns = new_turns
            host._render()

    def append_update_prompt(self, *, detail: str = "") -> None:
        """GitHub 업데이트 안내 + Update / Late 링크 (H1 ChatNotice)."""
        from iris.ui.chat.chat_notices import ChatNotice, ChatNoticeAction

        self.finish_typing()
        text = "업데이트가 가능합니다. 업데이트를 하시겠습니까?"
        extra = (detail or "").strip()
        if extra:
            text = f"{text} ({extra})"
        self._land_notice(
            ChatNotice(
                kind="update",
                body=text,
                actions=(
                    ChatNoticeAction("iris-update://apply", "[Update]"),
                    ChatNoticeAction("iris-update://later", "[Late]"),
                ),
            )
        )

    def append_ollama_cloud_login_prompt(self, text: str) -> None:
        """클라우드 미로그인 안내 + [로그인] 링크 (H1 ChatNotice)."""
        from iris.ui.chat.chat_notices import ChatNotice, ChatNoticeAction

        self.finish_typing()
        body = (text or "").strip() or (
            "Ollama 클라우드 미로그인입니다. Ollama 앱에서 로그인하거나 로컬 모델로 바꾸세요."
        )
        self._land_notice(
            ChatNotice(
                kind="ollama_login",
                body=body,
                actions=(ChatNoticeAction("iris-ollama-login://open", "[로그인]"),),
            )
        )

    def select_model_silent(self, runtime: str) -> bool:
        """시그널 없이 콤보 선택 변경. 해당 runtime이 없으면 False."""
        rt = (runtime or "").strip()
        if not rt:
            return False
        for i in range(self._model_combo.count()):
            if self._model_combo.itemData(i) == rt:
                self._model_guard_silent = True
                self._model_combo.blockSignals(True)
                self._model_combo.setCurrentIndex(i)
                self._model_combo.blockSignals(False)
                self._model_guard_silent = False
                self._model_guard_prev_index = i
                self._update_model_tooltip()
                self._input_area.input_bar.fit_model_picker()
                return True
        return False

    def append_iris_agent_update_prompt(self, *, detail: str = "") -> None:
        """Iris Agent 업데이트 안내 + 업데이트 / 나중에 링크 (H1 ChatNotice)."""
        from iris.ui.chat.chat_notices import ChatNotice, ChatNoticeAction

        self.finish_typing()
        text = "Iris Agent 업데이트가 가능합니다. 업데이트를 하시겠습니까?"
        extra = (detail or "").strip()
        if extra:
            text = f"{text} ({extra})"
        self._land_notice(
            ChatNotice(
                kind="iris_agent_update",
                body=text,
                actions=(
                    ChatNoticeAction("iris-agent-update://apply", "[업데이트]"),
                    ChatNoticeAction("iris-agent-update://later", "[나중에]"),
                ),
            )
        )

    def dismiss_iris_agent_update_prompt(self, note: str = "") -> None:
        """Iris Agent 업데이트 버튼 제거 (H1)."""
        self._strip_h1_action_links("iris-agent-update://")
        if (note or "").strip():
            self.append_message_instant("Iris", note.strip())

    def dismiss_update_prompt(self, note: str = "") -> None:
        """Update/Late 클릭 후 버튼 제거 (H1)."""
        self._strip_h1_action_links("iris-update://")
        if (note or "").strip():
            self.append_message_instant("Iris", note.strip())

    def set_mic_recording(self, recording: bool) -> None:
        self._waveform.set_listening(recording)

    def set_model_favorites(self, runtimes) -> None:
        self._model_favorites = {
            value.strip() for value in runtimes if isinstance(value, str) and value.strip()
        }

    def _on_model_favorite_toggled(self, runtime: str) -> None:
        if runtime.strip():
            self.model_favorite_toggled.emit(runtime.strip())

    def set_models(
        self,
        models: list["OllamaModelInfo"] | list[str],
        *,
        selected: str = "",
        ollama_online: bool = True,
    ) -> None:
        """Ollama 모델 목록으로 콤보 갱신 (표시=catalog, 값=runtime)."""
        from iris.infrastructure.ollama_client import OllamaModelInfo, display_name_from_runtime

        self._model_guard_silent = True
        self._model_combo.blockSignals(True)
        selected = selected.strip() or self.current_model()
        self._model_combo.clear()
        if not models and not selected:
            self._picker_models = []
            self._model_combo.addItem("(모델 없음 — Ollama 확인)", "")
            self._model_combo.blockSignals(False)
            self._model_guard_silent = False
            self._model_guard_prev_index = 0
            return

        from iris.infrastructure.iris_agent_errors import is_cloud_runtime_name
        from iris.infrastructure.model_descriptions import describe_model
        from iris.storage.api_providers import is_api_runtime_model

        built: list[PickerModel] = []
        for item in models:
            if isinstance(item, OllamaModelInfo):
                label = item.catalog_name or display_name_from_runtime(item.name)
                provider = ""
                if is_api_runtime_model(item.name):
                    # catalog "제공자 · 이름" → 표시는 이름만, 제공자는 그룹용
                    if " · " in label:
                        provider, label = label.split(" · ", 1)
                        provider = provider.strip()
                        label = label.strip()
                    if not label or label == item.name:
                        label = display_name_from_runtime(item.name)
                elif not item.catalog_name or label == item.name:
                    label = display_name_from_runtime(item.name)
                built.append(
                    PickerModel(
                        runtime=item.name,
                        label=label,
                        supports_tools=bool(item.supports_tools),
                        requires_subscription=bool(item.requires_subscription),
                        provider_name=provider,
                        provider_base=(item.endpoint or "").strip(),
                        is_api=is_api_runtime_model(item.name),
                        tool_support=item.tool_support,
                        availability=item.availability,
                        listing_description=item.listing_description or "",
                        price_class=item.price_class or "unknown",
                        modality=item.modality or "unknown",
                        retired=bool(item.retired),
                    )
                )
            else:
                runtime = str(item).strip()
                if runtime:
                    built.append(
                        PickerModel(
                            runtime=runtime,
                            label=display_name_from_runtime(runtime),
                        )
                    )

        if selected and not any(selected == m.runtime for m in built):
            alias = f"{selected}:latest"
            matching = next((m for m in built if not m.is_api and m.runtime == alias), None)
            if matching is not None:
                from dataclasses import replace

                built[built.index(matching)] = replace(matching, runtime=selected)
            else:
                label = display_name_from_runtime(selected)
                if not is_api_runtime_model(selected) and not is_cloud_runtime_name(selected):
                    state = "미설치" if ollama_online else "Ollama 연결 실패"
                    label = f"{selected} ({state})"
                built.append(PickerModel(runtime=selected, label=label))

        built.sort(key=picker_sort_key)

        self._picker_models = []
        for i, pm in enumerate(built):
            self._model_combo.addItem(pm.label, pm.runtime)
            self._model_combo.setItemData(i, pm.supports_tools, _ROLE_SUPPORTS_TOOLS)
            self._model_combo.setItemData(i, pm.requires_subscription, _ROLE_REQUIRES_SUB)
            self._model_combo.setItemData(i, pm.provider_name, _ROLE_PROVIDER_NAME)
            color_hex = picker_tier_color(pm)
            tip_extra = ""
            if pm.requires_subscription or pm.price_class == "paid":
                tip_extra = " (Pro/구독 전용)"
            elif not pm.supports_tools:
                tip_extra = " (도구 호출 미지원)"
            self._model_combo.setItemData(
                i, QBrush(QColor(color_hex)), Qt.ItemDataRole.ForegroundRole
            )
            if pm.is_api:
                tip = _api_blurb(pm) + tip_extra
            else:
                desc = describe_model(pm.runtime)
                tip = (desc or pm.runtime) + tip_extra
            self._model_combo.setItemData(i, tip, Qt.ItemDataRole.ToolTipRole)
            self._picker_models.append(pm)

        pick = selected.strip()
        idx = 0
        if pick:
            for i, pm in enumerate(built):
                if pick in (pm.runtime, pm.label):
                    idx = i
                    break
        self._model_combo.setCurrentIndex(idx)
        self._model_guard_prev_index = idx
        self._model_combo.blockSignals(False)
        self._model_guard_silent = False
        self._update_model_tooltip()
        self._input_area.input_bar.fit_model_picker()

    def set_model_status(self, text: str) -> None:
        """목록 로드 중/실패 상태 문구. 기존 런타임 id는 data에 유지."""
        prev = ""
        data = self._model_combo.currentData()
        if isinstance(data, str) and data.strip():
            prev = data.strip()
        self._model_guard_silent = True
        self._model_combo.blockSignals(True)
        self._model_combo.clear()
        self._picker_models = []
        self._model_combo.addItem(text, prev)
        self._model_combo.blockSignals(False)
        self._model_guard_silent = False
        self._model_guard_prev_index = 0
        self._input_area.input_bar.fit_model_picker()

    def set_context_usage(
        self, used: int, limit: int, *, advertised: int | None = None,
    ) -> None:
        """모델 선택 박스 안 원형 컨텍스트 게이지 갱신."""
        self._context_used = max(0, int(used))
        self._context_limit = max(1, int(limit))
        self._context_ring.set_usage(
            self._context_used, self._context_limit, advertised=advertised,
        )

    def _update_model_tooltip(self) -> None:
        """콤보 툴팁을 현재 선택 모델의 설명으로 갱신(없으면 기본 안내)."""
        from iris.infrastructure.model_descriptions import describe_model
        from iris.storage.api_providers import is_api_runtime_model

        runtime = self.current_model()
        if is_api_runtime_model(runtime):
            idx = self._model_combo.currentIndex()
            tip = self._model_combo.itemData(idx, Qt.ItemDataRole.ToolTipRole)
            self._model_combo.setToolTip(str(tip or "모델 선택"))
            return
        desc = describe_model(runtime)
        self._model_combo.setToolTip(desc or "모델 선택")

    def _confirm_special_model(self, *, requires_sub: bool, supports_tools: bool) -> bool:
        """Pro/도구미지원 선택 시 Iris HUD 안내. True면 선택 확정."""
        if requires_sub:
            return run_hud_confirm(
                self,
                title="유료 모델",
                badge="PRO",
                accent=_COLOR_MODEL_PRO.name(),
                body="이 모델은 Pro/구독 전용 유료 모델입니다.",
                hint="구독이 없으면 호출에 실패할 수 있습니다. 그래도 선택하시겠습니까?",
                ok_text="선택",
                cancel_text="취소",
            )
        if not supports_tools:
            return run_hud_confirm(
                self,
                title="도구 호출 미지원",
                badge="NO TOOLS",
                accent=TOKENS.text_muted,
                body="이 모델은 도구 호출을 지원하지 않습니다.",
                hint=(
                    "에이전트 사용(웹검색·스킬·MCP 등)에 어려움이 있을 수 있습니다. "
                    "그래도 선택하시겠습니까?"
                ),
                ok_text="선택",
                cancel_text="취소",
            )
        return True

    def _open_model_picker_menu(self) -> None:
        """+ 메뉴와 동일한 팝업 — 제공자 › (모델 다수) + 단일 모델."""
        if self._model_picker_menu is not None:
            self._model_picker_menu.hide()
            self._model_picker_menu.deleteLater()
            self._model_picker_menu = None
        local, ollama, brands, singles = split_picker_groups(
            self._picker_models, favorites=self._model_favorites
        )
        brand_rows = [
            (pid, brand_label(items, pid), len(items)) for pid, items in brands.items()
        ]
        menu = ModelPickerMenu(
            local=local,
            has_ollama=bool(ollama),
            brands=brand_rows,
            singles=singles,
            favorites=self._model_favorites,
            parent=self,
        )
        menu.open_local.connect(
            lambda: QTimer.singleShot(
                0,
                lambda: self._show_brand_dialog(
                    "LOCAL MODEL",
                    local,
                    hint="이 기기의 모델입니다. 어디서 불러왔든 여기서 고르면 그 모델로 답합니다.",
                ),
            )
        )
        menu.open_ollama.connect(
            lambda: QTimer.singleShot(0, lambda: self._show_brand_dialog("Ollama", ollama))
        )
        menu.open_brand.connect(self._on_open_brand)
        menu.model_chosen.connect(self._select_model_runtime)
        menu.favorite_toggled.connect(self._on_model_favorite_toggled)
        self._model_picker_menu = menu
        menu.popup_above(self._input_area.input_bar._model_shell)

    def _on_open_brand(self, brand_id: str) -> None:
        _local, _ollama, brands, _singles = split_picker_groups(
            self._picker_models, favorites=self._model_favorites
        )
        items = brands.get(brand_id) or []
        title = brand_label(items, brand_id)
        QTimer.singleShot(0, lambda: self._show_brand_dialog(title, items))

    def _show_brand_dialog(
        self, title: str, models: list[PickerModel], *, hint: str = ""
    ) -> None:
        dlg = ModelBrandDialog(
            title,
            models,
            None,
            hint=hint
            or (
                "시안=무료 · 주황=임베딩/이미지 등 · 붉음=유료 · 회색=가격 미확정 순. "
                "모델을 고른 뒤 「사용」을 누르세요."
            ),
            favorites=self._model_favorites,
        )
        dlg.model_chosen.connect(self._select_model_runtime)
        dlg.favorite_toggled.connect(self._on_model_favorite_toggled)
        dlg.exec()

    def _select_model_runtime(self, runtime: str) -> None:
        rt = (runtime or "").strip()
        if not rt:
            return
        for i in range(self._model_combo.count()):
            if self._model_combo.itemData(i) == rt:
                self._model_combo.setCurrentIndex(i)
                return

    def _on_model_index_changed(self, index: int) -> None:
        if self._model_guard_silent:
            return
        requires_sub = bool(self._model_combo.itemData(index, _ROLE_REQUIRES_SUB))
        supports_tools = self._model_combo.itemData(index, _ROLE_SUPPORTS_TOOLS)
        if supports_tools is None:
            supports_tools = True
        else:
            supports_tools = bool(supports_tools)

        needs_confirm = requires_sub or not supports_tools
        if needs_confirm:
            prev = self._model_guard_prev_index
            # 확인 전에는 이전 선택 유지
            self._model_guard_silent = True
            self._model_combo.blockSignals(True)
            self._model_combo.setCurrentIndex(prev)
            self._model_combo.blockSignals(False)
            self._model_guard_silent = False
            if not self._confirm_special_model(
                requires_sub=requires_sub, supports_tools=supports_tools
            ):
                return
            self._model_guard_silent = True
            self._model_combo.blockSignals(True)
            self._model_combo.setCurrentIndex(index)
            self._model_combo.blockSignals(False)
            self._model_guard_silent = False

        self._model_guard_prev_index = self._model_combo.currentIndex()
        self._update_model_tooltip()
        self._input_area.input_bar.fit_model_picker()
        self.model_changed.emit(self.current_model())

    def _scroll_log_to_bottom(self, *, deferred: bool = False) -> None:
        """Follow new output only while the user is at the H1 body tail."""
        def _do_scroll() -> None:
            host = self._transcript_h1
            self._scroll_programmatic += 1
            try:
                if self._scroll_user_hold and self._scroll_hold_value is not None:
                    host.set_scroll_y(max(0, int(self._scroll_hold_value)))
                elif self._scroll_follow_tail:
                    host.scroll_to_bottom()
            finally:
                self._scroll_programmatic -= 1

        if deferred:
            QTimer.singleShot(0, _do_scroll)
        else:
            _do_scroll()

    def _on_log_scroll_action(self, _action: int) -> None:
        # Dead path while `_log` is hidden; kept for leftover helpers.
        self._note_user_log_scroll(self._log.verticalScrollBar().sliderPosition())

    def _on_log_slider_moved(self, value: int) -> None:
        self._note_user_log_scroll(value)

    def _note_user_log_scroll(self, value: int | None = None) -> None:
        if self._scroll_programmatic:
            return
        host = self._transcript_h1
        if value is None:
            # Prefer iris-scroll:// cache from the same user gesture.
            value = int(host._scroll_y_cache)
            max_y = int(host._scroll_max_cache)
            if max_y <= 0 and host._view is not None:
                value = host.scroll_y()
                follow = host.at_bottom(threshold=2)
            else:
                follow = value >= max(0, max_y - 2)
        else:
            value = int(value)
            follow = host.at_bottom(threshold=2)
        self._scroll_follow_tail = bool(follow)
        self._scroll_user_hold = not self._scroll_follow_tail
        self._scroll_hold_value = value if self._scroll_user_hold else None

    def _reapply_held_log_scroll(self, _minimum: int = 0, maximum: int = 0) -> None:
        """Restore H1 hold / chase tail after content height changes."""
        if self._scroll_programmatic or self._applying_held_scroll:
            return
        host = self._transcript_h1
        self._applying_held_scroll = True
        self._scroll_programmatic += 1
        try:
            if self._scroll_user_hold and self._scroll_hold_value is not None:
                cap = int(maximum) if maximum > 0 else None
                y = int(self._scroll_hold_value)
                if cap is not None:
                    y = min(y, cap)
                host.set_scroll_y(max(0, y))
            elif self._scroll_follow_tail:
                host.scroll_to_bottom()
        finally:
            self._scroll_programmatic -= 1
            self._applying_held_scroll = False

    def set_mic_level(self, level: float) -> None:
        """상시 듣기 마이크 레벨 — 하단 주파수 바에 반영."""
        self._waveform.set_level(level)

    def set_speech_threshold_rms(self, speech_rms: float) -> None:
        """인식 감도 임계 — 점선 위치 갱신."""
        self._waveform.set_threshold_rms(speech_rms)

    def begin_user_listening(self) -> None:
        """상시 듣기 시작 — 상태 문구는 set_user_listening_status로 갱신."""
        self._user_listening_active = True

    def set_user_listening_status(self, status: str) -> None:
        """입력창 placeholder에 음성 상태 문구 표시 (푸른·흐린 글씨)."""
        self._user_listening_active = True
        text = (status or "").strip()
        self._input.setPlaceholderText(text or _DEFAULT_INPUT_PLACEHOLDER)
        pal = self._input.palette()
        pal.setColor(QPalette.ColorRole.PlaceholderText, _PLACEHOLDER_COLOR)
        self._input.setPalette(pal)

    def cancel_user_listening(self) -> None:
        self._user_listening_active = False
        self._input.setPlaceholderText(_DEFAULT_INPUT_PLACEHOLDER)
        pal = self._input.palette()
        pal.setColor(QPalette.ColorRole.PlaceholderText, _PLACEHOLDER_COLOR)
        self._input.setPalette(pal)

    def begin_stt_pending(self) -> None:
        """STT 대기 — H1에 You 턴 플레이스홀더."""
        from iris.ui.chat.chat_notices import ChatNotice, ChatNoticeAction

        if self._stt_pending:
            return
        self.finish_typing()
        mid = self._land_notice(
            ChatNotice(
                kind="stt_pending",
                body="",
                actions=(ChatNoticeAction("iris-stt://pending", "···"),),
            )
        )
        self._stt_pending = True
        self._stt_pending_msg_id = mid

    def complete_stt_pending(self, text: str) -> bool:
        """플레이스홀더를 인식 텍스트로 교체. pending 없으면 False."""
        from dataclasses import replace as dc_replace

        body = normalize_chat_body("You", prepare_chat_text(text))
        if not self._stt_pending:
            return False
        if not body:
            self.cancel_stt_pending()
            return True
        mid = (self._stt_pending_msg_id or "").strip()
        host = self.transcript()
        target_i = -1
        if mid:
            for i, turn in enumerate(host._turns):
                if turn.msg_id == mid:
                    target_i = i
                    break
        if target_i < 0:
            self._stt_pending = False
            self._stt_pending_msg_id = ""
            self.append_message_instant("You", body)
            return True
        visible = mask_unnecessary_chat_paths(body)
        host._turns[target_i] = dc_replace(
            host._turns[target_i],
            parts=(TextPart(markdown=visible),),
            msg_id="",
        )
        host._render()
        self._stt_pending = False
        self._stt_pending_msg_id = ""
        self.cancel_user_listening()
        return True

    def cancel_stt_pending(self, *, notice: str = "") -> None:
        """STT 실패/무시 — H1 플레이스홀더 턴 제거."""
        if not self._stt_pending:
            if notice:
                self.set_user_listening_status(notice)
            return
        mid = (self._stt_pending_msg_id or "").strip()
        host = self.transcript()
        if mid:
            host._turns = [t for t in host._turns if t.msg_id != mid]
            host._render()
        else:
            self._strip_h1_action_links("iris-stt://")
        self._stt_pending = False
        self._stt_pending_msg_id = ""
        if notice:
            self.set_user_listening_status(notice)

    def complete_user_message_typed(self, text: str) -> None:
        """음성 인식 완료 — pending이면 교체, 없으면 즉시 추가."""
        if self.complete_stt_pending(text):
            return
        self.cancel_user_listening()
        self.append_message_instant("You", text)

    def has_stt_pending(self) -> bool:
        return self._stt_pending

    @property
    def typing_buffer_text(self) -> str:
        """버퍼·스트림 중 누적 본문 (TTS 동기화용)."""
        return self._typing_text

    def clear_transcript(self) -> None:
        """세션 전환 — 로그·스트림·도구 카드를 비운다 (입력창은 유지)."""
        self._pending_stream_land = None
        self.finish_typing()
        self.cancel_user_listening()
        self.cancel_stt_pending()
        self._typing_timer.stop()
        self._stream_active = False
        self._stream_block_start = None
        self._typing_body_start = None
        self._typing_text = ""
        self._typing_index = 0
        self._typing_h1_pushed = 0
        self._typing_wait_for_tts_completion = False
        self._scroll_user_hold = False
        self._scroll_follow_tail = True
        self._scroll_hold_value = None
        self._tts_texts.clear()
        self._message_bodies.clear()
        self._last_tts_id = ""
        self._pending_iris_msg_id = ""
        self._tool_seq = 0
        self._block_buffer.reset()
        self._part_stream_buf = None
        self._shell_tool_blocks.clear()
        self._log._tool_blocks.clear()
        self._log._error_details.clear()
        self._log.clear()
        self.transcript().clear()

    def restore_messages(self, messages: list[dict[str, str]]) -> None:
        """저장된 세션을 타이핑 없이 다시 그린다.

        Batch land: one clear + per-turn append without re_render/scroll, then
        a single DOM paint and one deferred scroll. Per-message scroll used to
        call `_run_js_sync` → nested QEventLoop and freeze the chat surface.
        """
        self.clear_transcript()
        landed = 0
        for item in messages:
            role = str(item.get("role") or "").strip().lower()
            content = str(item.get("content") or "")
            if not content.strip():
                continue
            if role == "user":
                who = "You"
            elif role == "assistant":
                who = "Iris"
            else:
                continue
            if self._land_turn_on_h1(who, content, re_render=False, scroll=False):
                landed += 1
        if landed:
            self.transcript()._render()
            self._scroll_log_to_bottom(deferred=True)

    def append_message(self, who: str, text: str) -> None:
        """Iris 등 — 타이핑 효과로 출력 (TTS 동기화 없음)."""
        self.append_message_typed(who, text, speech_sync=False)

    def _message_block_format(self) -> QTextBlockFormat:
        fmt = QTextBlockFormat()
        fmt.setIndent(0)
        fmt.setTextIndent(0.0)
        fmt.setLeftMargin(0.0)
        return fmt

    def _clear_block_list(self, cursor: QTextCursor, fmt: QTextBlockFormat) -> None:
        lst = cursor.currentList()
        if lst is not None:
            lst.remove(cursor.block())
            cursor.setBlockFormat(fmt)

    def _begin_chat_message_cursor(self) -> QTextCursor:
        """새 메시지 블록을 문서 끝·좌측 정렬로 시작.

        직전 Iris 마크다운(<ul>/<li>)이 남긴 list/indent를 끊지 않으면
        다음 You/Iris 줄이 들여쓰기된 채 이어진다.
        직전 메시지 뒤 빈 줄은 간격으로 남기고, 그 다음 블록에 메시지를 쓴다.
        """
        cursor = self._log.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = self._message_block_format()
        if self._log.toPlainText().strip():
            if not cursor.block().text().strip():
                # 직전 메시지 trailing blank — 간격 유지, 메시지용 새 블록
                cursor.insertBlock(fmt)
            else:
                cursor.insertBlock(fmt)  # 빈 줄
                cursor.insertBlock(fmt)  # 메시지
        else:
            cursor.setBlockFormat(fmt)
        self._clear_block_list(cursor, fmt)
        return cursor

    def _append_trailing_blank_line(self) -> None:
        """메시지 직후 빈 줄 — You/Iris 사이 가독성."""
        cursor = self._log.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        if not cursor.block().text().strip():
            return
        fmt = self._message_block_format()
        cursor.insertBlock(fmt)
        self._clear_block_list(cursor, fmt)

    def append_message_instant(self, who: str, text: str) -> None:
        """사용자/비서 완성 턴 — H1 TextPart / parts_from_assistant_payload."""
        self.finish_typing()
        self._land_turn_on_h1(who, text)

    def append_error_message(self, summary: str, detail: str) -> None:
        """Separate operational diagnostics from ordinary assistant prose (H1)."""
        from iris.core.activity_privacy import redact_secrets
        from iris.ui.chat.chat_notices import ChatNotice, ChatNoticeAction

        self.finish_typing()
        key = str(len(self._log._error_details) + 1)
        self._log._error_details[key] = redact_secrets(detail)
        body = (summary or "").strip() or "오류"
        self._land_notice(
            ChatNotice(
                kind="error",
                body=body,
                actions=(ChatNoticeAction(f"iris-error://{key}", "자세히 보기"),),
            )
        )

    def show_diagram(self, html_path: str, title: str = "") -> bool:
        """로그와 입력창 사이 카드에 archify HTML을 연다. 파일이 없으면 False."""
        path = Path(html_path)
        if not path.is_file():
            return False
        card = self._ensure_diagram_card()
        card.setFixedHeight(self._diagram_card_height())
        card.show_file(path, title=title)
        card.show()
        return True

    def set_mcp_app_resource_resolver(
        self, resolver: AppUiResourceResolver | None
    ) -> None:
        """Attach the existing MCP transport's synchronous resources/read hook."""
        self._mcp_app_resource_resolver = resolver

    def _app_consent_store_path(self):
        return getattr(self, "_app_consent_path", None)

    def _ask_app_consent(
        self,
        *,
        app_id: str,
        title: str = "",
        resource_uri: str = "",
        server_name: str = "",
    ) -> bool:
        hook = getattr(self, "_ask_app_consent_hook", None)
        if callable(hook):
            try:
                return bool(
                    hook(
                        app_id=app_id,
                        title=title,
                        resource_uri=resource_uri,
                        server_name=server_name,
                    )
                )
            except TypeError:
                return bool(hook())
        # parent=None: frameless MainWindow must not own modal children.
        dialog = QMessageBox(None)
        dialog.setWindowTitle("외부 앱 허용")
        label = (title or "").strip() or app_id
        lines = [f"‘{label}’ ({app_id})을(를) 열까요?"]
        uri = (resource_uri or "").strip()
        if uri:
            lines.append(uri)
        server = (server_name or "").strip()
        if server:
            lines.append(f"서버: {server}")
        dialog.setText("\n".join(lines))
        dialog.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        yes = dialog.button(QMessageBox.StandardButton.Yes)
        no = dialog.button(QMessageBox.StandardButton.No)
        if yes is not None:
            yes.setText("허용")
        if no is not None:
            no.setText("취소")
        dialog.setDefaultButton(QMessageBox.StandardButton.No)
        return dialog.exec() == QMessageBox.StandardButton.Yes

    def _ensure_app_open_consent(self, entry: object) -> bool:
        from iris.apps.consent import decide_consent

        app_id = str(getattr(entry, "id", "") or "").strip()
        source = str(getattr(entry, "source", "") or "").strip()
        title = str(getattr(entry, "title", "") or "").strip()
        resource_uri = str(getattr(entry, "resource_uri", "") or "").strip()
        server_name = str(getattr(entry, "server_name", "") or "").strip()
        decision = decide_consent(
            app_id,
            source=source,
            path=self._app_consent_store_path(),
            ask_consent=self._ask_app_consent,
            title=title,
            resource_uri=resource_uri,
            server_name=server_name,
        )
        return bool(decision.allowed)

    def _open_directory_app(self, entry: object) -> bool:
        from iris.engine.app_ui import app_ui_from_tool_meta

        if not self._ensure_app_open_consent(entry):
            return False
        title = str(getattr(entry, "title", "") or "앱")
        resource_uri = str(getattr(entry, "resource_uri", "") or "")
        resolver = getattr(self, "_mcp_app_resource_resolver", None)
        server_name = str(getattr(entry, "server_name", "") or "").strip()
        if resolver is None and server_name and resource_uri.lower().startswith("ui://"):
            from iris.apps.mcp_resource import read_configured_mcp_resource

            def configured_resolver(uri: str) -> object:
                return read_configured_mcp_resource(server_name, uri)

            resolver = configured_resolver
        offer = app_ui_from_tool_meta(
            {"ui": {"resourceUri": resource_uri}},
            default_title=title,
            resolver=resolver,
        )
        if offer is None or not (offer.html_path or "").strip():
            self.show_attach_notice("이 앱 리소스는 아직 열 수 없습니다.")
            return False
        app_id = str(getattr(entry, "id", "") or "").strip()
        return self.show_app_host(
            offer.html_path, title=offer.title, offer_id=app_id
        )

    def open_ui_resource(self, resource_uri: str, title: str = "앱") -> bool:
        """Host-side resolve for sidecar ui:// offers that arrived without html_path."""
        from urllib.parse import urlparse

        from iris.apps.directory import SOURCE_INSTALLED, AppDirectoryEntry
        from iris.apps.mcp_resource import resolve_ui_resource
        from iris.engine.app_ui import materialize_mcp_app_resource

        uri = (resource_uri or "").strip()
        if not uri.lower().startswith("ui://"):
            return False
        label = (title or "앱").strip() or "앱"
        matched = None
        for candidate in self._app_directory_store().list():
            if str(getattr(candidate, "resource_uri", "") or "").strip() == uri:
                matched = candidate
                break
        if matched is None:
            host = (urlparse(uri).netloc or "").strip() or uri
            matched = AppDirectoryEntry(
                id=host,
                title=label,
                summary="",
                resource_uri=uri,
                source=SOURCE_INSTALLED,
            )
        if not self._ensure_app_open_consent(matched):
            return False
        response = resolve_ui_resource(uri)
        if response is None:
            self.show_attach_notice("이 앱 리소스는 아직 열 수 없습니다.")
            return False
        path = materialize_mcp_app_resource(uri, response)
        if path is None:
            self.show_attach_notice("이 앱 리소스는 아직 열 수 없습니다.")
            return False
        return self.show_app_host(str(path), title=label)

    def show_app_host(
        self, html_path: str, title: str = "앱", *, offer_id: str = ""
    ) -> bool:
        """로그와 입력창 사이 별도 슬롯에 App Host 카드를 연다. 파일이 없으면 False."""
        path = Path(html_path)
        if not path.is_file():
            return False
        card = self._ensure_app_host_card()
        card.setFixedHeight(self._app_host_card_height())
        offer = AppHostOffer(
            title=(title or "앱").strip() or "앱",
            html_path=str(path),
            offer_id=str(offer_id or "").strip(),
            offer_count=len(self._chat_app_offers),
        )
        return bool(card.show_offer(offer))

    @property
    def active_chat_app_offer_id(self) -> str:
        return self._active_chat_app_offer_id

    def list_chat_app_offers(self) -> list[ChatAppOffer]:
        """Registered offers in insertion order (oldest first, newest last)."""
        return list(self._chat_app_offers.values())

    def present_chat_app_offer(self, offer: ChatAppOffer) -> bool:
        """Register offer, append AppPart inline on H1 transcript (default).

        Slot AppHostCard is not opened here — use reopen_chat_app_offer /
        show_app_host for legacy reopen / pip / fullscreen slot. Cap: MAX_CHAT_APP_OFFERS.
        """
        try:
            host = to_app_host_offer(offer)
        except (TypeError, ValueError):
            return False
        oid = str(offer.offer_id or "").strip()
        if not oid:
            return False
        html_text = str(getattr(offer, "html", "") or "")
        if not html_text.strip():
            path = Path(str(host.html_path or "").strip())
            if not path.is_file():
                return False
            try:
                html_text = path.read_text(encoding="utf-8")
            except OSError:
                return False
        title = (host.title or offer.title or "앱").strip() or "앱"
        try:
            app_part = gated_app_part(title, html_text, display_mode="inline")
        except IncompleteAppHtmlError:
            return False
        if oid not in self._chat_app_offers:
            while len(self._chat_app_offers) >= MAX_CHAT_APP_OFFERS:
                oldest = next(iter(self._chat_app_offers))
                self._chat_app_offers.pop(oldest, None)
        self._chat_app_offers[oid] = offer
        turn_id = str(getattr(offer, "turn_id", "") or "").strip()
        self.transcript().append_turn(
            "assistant",
            [app_part],
            msg_id=turn_id or oid,
        )
        self._active_chat_app_offer_id = oid
        self.append_app_note(offer)
        return True

    def append_app_note(self, offer: ChatAppOffer) -> None:
        """앱 한 줄. 다시 보기가 App Host를 다시 연다. TTS 본문으로 등록하지 않는다."""
        from iris.ui.chat.chat_notices import ChatNotice, ChatNoticeAction

        label = (offer.title or "앱").strip() or "앱"
        self.finish_typing()
        self._land_notice(
            ChatNotice(
                kind="app_note",
                body=f"{label} ·",
                actions=(ChatNoticeAction(app_href(offer.offer_id), "다시 보기"),),
            )
        )

    def reopen_chat_app_offer(self, offer_id: str) -> bool:
        oid = str(offer_id or "").strip()
        offer = self._chat_app_offers.get(oid)
        if offer is None:
            return False
        shown = self.show_app_host(
            offer.html_path, title=offer.title, offer_id=oid
        )
        if shown:
            self._active_chat_app_offer_id = oid
        return bool(shown)

    def append_diagram_note(
        self,
        html_path: str,
        title: str = "",
        *,
        kind: str = "",
    ) -> None:
        """DiagramPart on H1 (primary). Opens via card link → show_diagram."""
        path = str(html_path or "").strip()
        if not path:
            return
        self.finish_typing()
        label = (title or "구조도").strip() or "구조도"
        self.transcript().append_turn(
            "assistant",
            [
                DiagramPart(
                    path=path,
                    kind=str(kind or "").strip(),
                    title=label,
                )
            ],
        )

    def _diagram_card_height(self) -> int:
        from iris.ui.chat.diagram_card import card_height_px

        return card_height_px(self.height())

    def _ensure_diagram_card(self):
        card = getattr(self, "_diagram_card", None)
        if card is not None:
            return card
        from iris.ui.chat.diagram_card import DiagramCard

        card = DiagramCard(self)
        # handle, h1, [diagram], [app_host?], spacing, input
        self.layout().insertWidget(2, card, 0)
        self._diagram_card = card
        return card

    def _app_host_card_height(self) -> int:
        from iris.ui.chat.diagram_card import card_height_px

        return card_height_px(self.height())

    def _ensure_app_host_card(self):
        card = getattr(self, "_app_host_card", None)
        if card is not None:
            return card
        from iris.ui.chat.app_host_card import AppHostCard

        card = AppHostCard(self)
        # Legacy reopen/pip slot only — not default present (T5/T9).
        # handle, h1, [diagram?], [app_host], spacing, input
        idx = 3 if getattr(self, "_diagram_card", None) is not None else 2
        self.layout().insertWidget(idx, card, 0)
        self._app_host_card = card
        return card

    def _sync_diagram_card_height(self) -> None:
        card = getattr(self, "_diagram_card", None)
        if card is not None and card.isVisible():
            card.setFixedHeight(self._diagram_card_height())

    def _sync_app_host_card_height(self) -> None:
        card = getattr(self, "_app_host_card", None)
        if card is not None and card.isVisible():
            card.setFixedHeight(self._app_host_card_height())

    def append_note(self, text: str) -> None:
        """앱이 붙이는 작은 안내 줄(참고한 이전 대화, 모델 전환 등).

        Iris 답변이 아니다 — notice- msg_id로 H1에 착지해 [재생]/TTS를 건너뛴다.
        """
        from iris.ui.chat.chat_notices import ChatNotice

        body = " ".join((text or "").split())
        if not body:
            return
        self.finish_typing()
        self._land_notice(ChatNotice(kind="note", body=body))

    def insert_tool_block(
        self,
        *,
        title: str,
        command: str = "",
        output: str = "",
        status: str = "ok",
        block_id: str | None = None,
        phase: str | None = None,
        allow_always: bool = True,
        **_kwargs,
    ) -> str:
        """Cursor식 도구/셸 실행 카드를 H1 transcript에 인라인 삽입."""
        self.finish_typing()
        self._tool_seq += 1
        bid = (block_id or f"tool{self._tool_seq}").strip() or f"tool{self._tool_seq}"
        block = ToolShellBlock(
            title=title or "Shell",
            command=command or "",
            output=output or "",
            status=status or "ok",
            block_id=bid,
            collapsed=False,
            phase=(phase or "done").strip() or "done",
            allow_always=bool(allow_always),
        )
        self._shell_tool_blocks[bid] = block
        self._log._tool_blocks[bid] = block
        part = ToolShellPart(
            title=block.title,
            command=block.command,
            output=block.output,
            status=block.status,
            block_id=bid,
            collapsed=block.collapsed,
            phase=block.phase,
            allow_always=block.allow_always,
        )
        self.transcript().upsert_tool_shell_part(part)
        return bid

    def replace_tool_block(
        self,
        block_id: str,
        *,
        title: str | None = None,
        command: str | None = None,
        output: str | None = None,
        status: str | None = None,
        phase: str | None = None,
        allow_always: bool | None = None,
        **_kwargs,
    ) -> bool:
        """Same block_id partial update on H1 (no full transcript rewrite when DOM patch works)."""
        bid = (block_id or "").strip()
        if not bid:
            return False
        prev = self._shell_tool_blocks.get(bid) or self._log._tool_blocks.get(bid)
        if prev is None:
            return False
        block = ToolShellBlock(
            title=prev.title if title is None else (title or "Shell"),
            command=prev.command if command is None else (command or ""),
            output=prev.output if output is None else (output or ""),
            status=prev.status if status is None else (status or "ok"),
            block_id=bid,
            collapsed=prev.collapsed,
            phase=(
                prev.phase
                if phase is None
                else ((phase or "done").strip() or "done")
            ),
            allow_always=(
                prev.allow_always if allow_always is None else bool(allow_always)
            ),
        )
        self._shell_tool_blocks[bid] = block
        self._log._tool_blocks[bid] = block
        part = ToolShellPart(
            title=block.title,
            command=block.command,
            output=block.output,
            status=block.status,
            block_id=bid,
            collapsed=block.collapsed,
            phase=block.phase,
            allow_always=block.allow_always,
        )
        return bool(self.transcript().upsert_tool_shell_part(part))

    def _on_h1_shell_approval(self, anchor: str) -> None:
        """H1 iris-run/always/skip/mode → shell_gate.decide (+ allowlist)."""
        handle_shell_approval_click(
            self._log,
            self._shell_tool_blocks,
            anchor or "",
        )
        # Keep H1 card in sync after skip / status mutations.
        bid = ""
        for scheme in ("iris-run://", "iris-always://", "iris-skip://", "iris-mode://"):
            if (anchor or "").startswith(scheme):
                bid = (anchor or "").removeprefix(scheme).strip()
                break
        block = self._shell_tool_blocks.get(bid)
        if block is not None:
            self.replace_tool_block(
                bid,
                title=block.title,
                command=block.command,
                output=block.output,
                status=block.status,
                phase=block.phase,
                allow_always=block.allow_always,
            )

    def begin_stream_message(
        self,
        who: str,
        *,
        speech_sync: bool = True,
        wait_for_tts_completion: bool = False,
    ) -> None:
        """LLM 스트리밍 — H1 PartStreamBuffer가 보이는 로그. TTS 타이머는 유지."""
        self.finish_typing()
        self._stream_active = True
        self._stream_who = who
        self._pending_iris_msg_id = (
            self._allocate_message_id() if who.strip().lower() == "iris" else ""
        )
        self._stream_block_start = None
        self._typing_body_start = None
        self._typing_render_markdown = who.strip().lower() == "iris"
        self._typing_text = ""
        self._typing_index = 0
        self._typing_h1_pushed = 0
        self._typing_speech_sync = speech_sync
        self._typing_speech_duration_ms = None
        self._typing_speech_start = None
        self._typing_wait_for_tts_completion = bool(speech_sync and wait_for_tts_completion)
        self._typing_timer.stop()
        self._block_buffer.reset()
        self.begin_transcript_stream(
            role=self._role_for_who(who),
            msg_id=self._pending_iris_msg_id,
        )

    def append_stream_chunk(self, text: str) -> None:
        """스트리밍 청크 — 버퍼 후 plain typing이 H1로 한 글자씩 밀어 넣음."""
        if not text:
            return
        if not self._stream_active:
            self.begin_stream_message("Iris", speech_sync=self._typing_speech_sync)
        self._append_typing_buffer(text)
        self._block_buffer.feed(text)
        if self._typing_speech_sync:
            # TTS 경로: 즉시 덤프하지 않고 sync_typing_to_speech 틱이 H1에 드립.
            return
        # speech_sync=False: mid-stream에도 plain typing 타이머로 H1 drip.
        self._start_plain_typing_timer()

    def _flush_stream_ui(self) -> None:
        """Legacy `_log` paint no-op — H1 stream updates via typing drip / PartStream."""
        return

    def _plain_typing_behind(self) -> bool:
        if self._typing_speech_sync:
            return False
        raw = self._typing_text or ""
        if not raw:
            return False
        return self._typing_index < self._typing_reveal_limit()

    @staticmethod
    def _turn_is_tool_shell_card(turn: Any) -> bool:
        """Fake shell-{bid} or ToolShell-only turns must survive stream land pops."""
        mid = str(getattr(turn, "msg_id", "") or "")
        if mid.startswith("shell-"):
            return True
        parts = getattr(turn, "parts", ()) or ()
        return bool(parts) and all(isinstance(p, ToolShellPart) for p in parts)

    def _pop_stream_turn_before_land(self, host: Any, mid: str) -> list[ToolShellPart]:
        """Remove the stream placeholder; never drop a ToolShell-only turn.

        Returns ToolShellParts rescued from a popped stream turn so they can be
        re-attached after the final land.
        """
        rescued: list[ToolShellPart] = []
        if host is None or not getattr(host, "_turns", None):
            return rescued
        mid = str(mid or "")
        turns = host._turns
        if mid:
            for i in range(len(turns) - 1, -1, -1):
                if str(getattr(turns[i], "msg_id", "") or "") == mid:
                    rescued = [
                        p
                        for p in (getattr(turns[i], "parts", ()) or ())
                        if isinstance(p, ToolShellPart)
                    ]
                    turns.pop(i)
                    host._reset_stream_state()
                    return rescued
            return rescued
        for i in range(len(turns) - 1, -1, -1):
            if self._turn_is_tool_shell_card(turns[i]):
                continue
            rescued = [
                p
                for p in (getattr(turns[i], "parts", ()) or ())
                if isinstance(p, ToolShellPart)
            ]
            turns.pop(i)
            host._reset_stream_state()
            return rescued
        return rescued

    def _reattach_tool_shell_parts(self, host: Any, parts: list[ToolShellPart]) -> None:
        upsert = getattr(host, "upsert_tool_shell_part", None)
        if not callable(upsert):
            return
        for part in parts:
            try:
                upsert(part)
            except Exception:
                pass

    def _apply_deferred_stream_land(self) -> None:
        pending = self._pending_stream_land
        if not pending:
            return
        who, body, mid = pending
        self._pending_stream_land = None
        self.finish_transcript_stream()
        host = self.transcript()
        rescued = self._pop_stream_turn_before_land(host, mid)
        if body:
            self._land_turn_on_h1(who, body, msg_id=mid)
        self._reattach_tool_shell_parts(host, rescued)

    def end_stream_message(self, final_text: str | None = None) -> None:
        """스트림 종료 — H1에 정규화 본문을 parts로 재착지 (matrix/templates)."""
        if final_text is not None:
            final_text = prepare_chat_text(final_text)
        if not self._stream_active:
            if final_text:
                self.append_message("Iris", final_text)
            return
        who = getattr(self, "_stream_who", "Iris")
        self._finalize_typing_buffer(
            who, final_text if final_text is not None else self._typing_text
        )
        self._block_buffer.set_final(self._typing_text)
        mid = self._pending_iris_msg_id or ""
        if not self._typing_speech_sync and self._plain_typing_behind():
            self._pending_stream_land = (who, self._typing_text, mid)
            self._stream_active = False
            self._stream_block_start = None
            self._start_plain_typing_timer()
            return
        self._pending_stream_land = None
        # Catch up any unpushed drip once, then land (stop-button clear after land).
        if not self._typing_speech_sync:
            self._flush_typing_h1_remainder()
        self.finish_transcript_stream()
        host = self.transcript()
        rescued = self._pop_stream_turn_before_land(host, mid)
        if self._typing_text:
            self._land_turn_on_h1(who, self._typing_text, msg_id=mid)
        self._reattach_tool_shell_parts(host, rescued)
        self._stream_active = False
        self._stream_block_start = None
        # Plain stream: full body landed — clear leftover buffer (sticky stop / scroll yank).
        # speech_sync keeps TTS wait / buffered typing fallback.
        if not self._typing_speech_sync:
            self.finish_typing()
        else:
            self._ensure_buffered_typing_fallback()

    def append_message_typed(
        self,
        who: str,
        text: str,
        *,
        speech_sync: bool = False,
    ) -> None:
        """완성 턴을 H1에 착지. speech_sync면 TTS 타이머만 유지 (표시는 H1)."""
        self.finish_typing()
        body = normalize_chat_body(who, prepare_chat_text(text))
        if not body:
            return
        role = self._role_for_who(who)
        is_assistant = role == "assistant"
        if is_assistant and not assistant_visible_text(body, streaming=False).strip():
            return
        if not speech_sync:
            if not is_assistant:
                self.append_message_instant(who, text)
                return
            mid = self._allocate_message_id()
            self._stream_active = False
            self._stream_who = who
            self._pending_iris_msg_id = mid
            self._stream_block_start = None
            self._typing_body_start = None
            self._typing_render_markdown = True
            self._typing_text = body
            self._typing_index = 0
            self._typing_h1_pushed = 0
            self._typing_speech_sync = False
            self._typing_speech_duration_ms = None
            self._typing_speech_start = None
            self._typing_timer.stop()
            self._block_buffer.reset()
            self._block_buffer.set_final(body)
            self.begin_transcript_stream(role=role, msg_id=mid)
            self._pending_stream_land = (who, body, mid)
            self._start_plain_typing_timer()
            return
        mid = self._land_turn_on_h1(who, body)
        self._pending_iris_msg_id = mid if who.strip().lower() == "iris" else ""
        self._typing_body_start = None
        self._typing_render_markdown = is_assistant
        self._typing_text = body
        self._typing_index = 0
        self._typing_h1_pushed = 0
        self._typing_speech_sync = True
        self._typing_speech_duration_ms = None
        self._typing_speech_start = None
        self._typing_timer.stop()

    def sync_typing_to_speech(
        self,
        duration_ms: float,
        *,
        visible_len: int | None = None,
        spoken_len: int | None = None,
    ) -> None:
        """TTS 재생 길이에 맞춰 대기 중인 본문 타이핑을 시작한다."""
        if self._typing_timer.isActive():
            return
        if not self._typing_text or not self._typing_speech_sync:
            return
        prose_len = prose_char_count(self._typing_text)
        text_len = visible_len if visible_len is not None else prose_len
        if spoken_len is not None and spoken_len > 0:
            scaled = scale_typing_duration_ms(duration_ms, text_len, spoken_len)
        else:
            # ponytail: TTS와 동일 속도로 맞추면 "TTS가 들리기 전에 텍스트가 따라오는"
            # 체감이 약해진다. 요청대로 약간 더 빠르게 진행한다.
            scaled = float(duration_ms)
        # ponytail: 더 빠른 타이핑을 강제하되, 최소 글자/초 상한은 함께 보정한다.
        typing_speed_up_factor = 0.85
        min_chars_per_sec = TYPING_SPEECH_MIN_CHARS_PER_SEC * 1.25
        scaled *= float(typing_speed_up_factor)
        self._typing_speech_duration_ms = effective_typing_duration_ms(
            prose_len,
            scaled,
            min_chars_per_sec=min_chars_per_sec,
        )
        self._typing_speech_start = None
        self._typing_timer.setInterval(TYPING_INTERVAL_MS)
        if not self._typing_timer.isActive():
            self._typing_timer.start()
        self._typing_wait_for_tts_completion = False

    def extend_typing_for_speech_segment(
        self,
        spoken: str,
        duration_ms: float,
    ) -> None:
        """후속 TTS 세그먼트 — 타이핑 타임라인 예산을 이어서 확장."""
        if not self._typing_text or not self._typing_speech_sync:
            return
        remaining = prose_char_count(self._typing_text) - self._typing_index
        if remaining <= 0:
            return
        spoken_len = max(len((spoken or "").strip()), 1)
        scaled = scale_typing_duration_ms(duration_ms, remaining, spoken_len)
        if self._typing_speech_start is None:
            self.sync_typing_to_speech(
                duration_ms,
                visible_len=remaining,
                spoken_len=spoken_len,
            )
            return
        elapsed_ms = (time.monotonic() - self._typing_speech_start) * 1000.0
        typing_speed_up_factor = 0.85
        min_chars_per_sec = TYPING_SPEECH_MIN_CHARS_PER_SEC * 1.25
        scaled *= float(typing_speed_up_factor)
        self._typing_speech_duration_ms = extend_typing_timeline_ms(
            elapsed_ms,
            remaining,
            scaled,
            min_chars_per_sec=min_chars_per_sec,
        )

    def on_speech_typing_finished(self, *, flush: bool = True) -> None:
        """TTS 종료·중단 시 남은 글자를 즉시 표시 (다구간 TTS는 flush=False)."""
        if flush and self._typing_speech_sync:
            self.finish_typing()

    def is_typing_active(self) -> bool:
        """타이핑 효과가 아직 끝나지 않았으면 True (TTS 대기 포함)."""
        if self._pending_stream_land is not None:
            return True
        if self._typing_wait_for_tts_completion and bool(self._typing_text):
            return True
        if self._typing_timer.isActive():
            return True
        limit = self._typing_reveal_limit()
        if limit > 0 and self._typing_index < limit:
            return True
        return bool(self._typing_text) and self._typing_body_start is not None

    def finish_typing(self) -> None:
        """진행 중인 타이핑 효과를 즉시 완료한다."""
        if not self._typing_timer.isActive() and not self._typing_text and not self._pending_stream_land:
            return
        self._typing_timer.stop()
        if self._pending_stream_land is not None:
            if not self._typing_speech_sync:
                self._flush_typing_h1_remainder()
            self._apply_deferred_stream_land()
            self._stream_active = False
            self._stream_block_start = None
        if self._typing_render_markdown and self._typing_body_start is not None:
            self._render_markdown_body()
        elif self._typing_index < self._typing_reveal_limit():
            self._typing_index = self._typing_reveal_limit()
            self._push_typing_h1_delta()
            self._replace_typing_body()
        had_body = bool(self._typing_text) or self._typing_body_start is not None
        legacy_log = self._typing_body_start is not None
        self._typing_text = ""
        self._typing_index = 0
        self._typing_h1_pushed = 0
        self._typing_speech_sync = False
        self._typing_wait_for_tts_completion = False
        self._typing_speech_duration_ms = None
        self._typing_speech_start = None
        self._typing_body_start = None
        self._typing_render_markdown = False
        self._pending_iris_msg_id = ""
        self._block_buffer.reset()
        if legacy_log:
            self._append_trailing_blank_line()
            self._scroll_log_to_bottom()
        if had_body:
            self.typing_finished.emit()

    def _append_typing_buffer(self, chunk: str) -> None:
        """타이핑 버퍼만 확장 — 스트리밍 중 화면에는 아직 표시하지 않음."""
        if not chunk:
            return
        old_prose = prose_char_count(self._typing_text)
        self._typing_text += chunk
        if (
            self._typing_speech_sync
            and self._typing_speech_duration_ms
            and self._typing_speech_start is not None
            and old_prose > 0
        ):
            new_prose = prose_char_count(self._typing_text)
            if new_prose > old_prose:
                self._typing_speech_duration_ms *= new_prose / old_prose

    def _finalize_typing_buffer(self, who: str, final_text: str) -> None:
        """스트림 종료 시 정규화 본문으로 버퍼 확정."""
        body = normalize_chat_body(who, prepare_chat_text(final_text))
        old = self._typing_text
        self._typing_text = body
        if self._typing_index > len(body):
            self._typing_index = len(body)
        if self._typing_speech_sync and self._typing_speech_duration_ms and old:
            old_prose = prose_char_count(old)
            new_prose = prose_char_count(body)
            if old_prose > 0:
                self._typing_speech_duration_ms *= new_prose / old_prose

    def _ensure_buffered_typing_fallback(self) -> None:
        """TTS가 시작되지 않은 스트림 — 일반 타이핑으로 폴백."""
        if self._typing_wait_for_tts_completion:
            return
        if (
            not self._typing_text
            or not self._typing_speech_sync
            or self._typing_speech_duration_ms is not None
            or self._typing_timer.isActive()
        ):
            return
        self._typing_speech_sync = False
        self._start_plain_typing_timer()

    def _start_plain_typing_timer(self) -> None:
        """TTS 속도가 없을 때 한 글자씩 연다. 이미 따라잡았으면 그대로 둔다."""
        if self._typing_index >= self._typing_reveal_limit():
            return
        if not self._typing_timer.isActive():
            self._typing_timer.setInterval(plain_typing_step()[0])
            self._typing_timer.start()

    def _typing_reveal_limit(self) -> int:
        """How far `_typing_index` may advance.

        Plain H1 drip uses raw code units of `_typing_text`. Speech sync keeps
        prose-based pacing (code fences excluded from the clock).
        """
        if self._typing_speech_sync:
            return prose_char_count(self._typing_text)
        return len(self._typing_text or "")

    def _typing_h1_reveal_end(self) -> int:
        """Raw end index in `_typing_text` that H1 should show for `_typing_index`."""
        raw = self._typing_text or ""
        raw_len = len(raw)
        idx = max(0, int(self._typing_index))
        if not self._typing_speech_sync:
            return min(idx, raw_len)
        prose_len = prose_char_count(raw)
        if idx <= 0:
            return 0
        if prose_len <= 0 or idx >= prose_len:
            return raw_len
        return min(raw_len, (idx * raw_len) // prose_len)

    def _push_typing_h1_delta(self) -> None:
        """Push newly revealed raw slice to H1 PartStream."""
        end = self._typing_h1_reveal_end()
        start = max(0, int(self._typing_h1_pushed))
        if end <= start:
            return
        delta = (self._typing_text or "")[start:end]
        if delta:
            self.push_transcript_chunk(delta)
        self._typing_h1_pushed = end

    def _flush_typing_h1_remainder(self) -> None:
        """Push any still-buffered chars to H1 once (stream end catch-up)."""
        raw_len = len(self._typing_text or "")
        if self._typing_h1_pushed >= raw_len:
            return
        self._typing_index = self._typing_reveal_limit()
        self._push_typing_h1_delta()

    def fallback_typing_if_waiting_for_tts(self) -> None:
        """TTS 시작/합성이 실패한 경우만 타이핑 대기를 해제하고 폴백 시작."""
        if not self._typing_wait_for_tts_completion:
            return
        self._typing_wait_for_tts_completion = False
        self._ensure_buffered_typing_fallback()

    def _iris_paint_html(self, body: str) -> str:
        """스트리밍·타이핑 중 화면. 원문 버퍼는 바꾸지 않는다."""
        # Segment rendering keeps unfinished code in its card and never cuts
        # generated HTML or fence delimiters at the typing cursor.
        from iris.core.chat_block_parser import streaming_body_segments, ProseSegment

        # Keep Markdown context across fences (e.g. lists containing code).
        from iris.ui.chat.chat_blocks import format_fence_info

        segments = streaming_body_segments(parse_chat_segments(body), self._typing_index)
        source = "".join(
            seg.text
            if isinstance(seg, ProseSegment)
            else (
                f"\n\n```{format_fence_info(seg.language, seg.path, seg.start_line, seg.end_line)}"
                f"\n{seg.code}\n```\n\n"
            )
            for seg in segments
            if hasattr(seg, "text") or hasattr(seg, "code")
        )
        visible = assistant_visible_text(source, streaming=bool(self._stream_active))
        return render_iris_message(visible) if visible.strip() else ""

    def _replace_typing_body(self) -> None:
        """타이핑 본문 — H1 drip가 보이는 경로이면 `_log`는 건드리지 않는다."""
        if self._typing_body_start is None:
            return
        start = self._stream_block_start or self._typing_body_start
        if self._typing_render_markdown:
            html_body = self._iris_paint_html(self._typing_text)
        else:
            html_body = streaming_segments_html(
                parse_chat_segments(self._typing_text),
                self._typing_index,
                render_markdown=self._typing_render_markdown,
                tool_blocks=self._log._tool_blocks,
            )
        cursor = self._log.textCursor()
        cursor.setPosition(start)
        cursor.movePosition(
            QTextCursor.MoveOperation.End,
            QTextCursor.MoveMode.KeepAnchor,
        )
        cursor.removeSelectedText()
        if html_body:
            prefetch_chat_html_images(self._log, html_body)
            cursor.insertHtml(html_body)
        # setTextCursor는 캐럿을 보이게 하려고 뷰를 끌어내린다 — 읽기 전용 로그라 생략.

    def _render_markdown_body(self) -> None:
        """타이핑 완료 후 마크다운 원문을 렌더링된 HTML로 교체."""
        if self._typing_body_start is None or not self._typing_text:
            return
        body = self._typing_text
        start = self._stream_block_start or self._typing_body_start
        cursor = self._log.textCursor()
        cursor.setPosition(start)
        cursor.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
        cursor.removeSelectedText()
        self._insert_iris_body(cursor, body, self._take_pending_iris_id())

    def _type_next_chunk(self) -> None:
        limit = self._typing_reveal_limit()
        if self._typing_index >= limit:
            self._typing_timer.stop()
            if self._stream_active:
                return
            if self._pending_stream_land is not None:
                self._apply_deferred_stream_land()
                self._stream_block_start = None
            if self._typing_render_markdown and self._typing_body_start is not None:
                self._render_markdown_body()
            had_body = bool(self._typing_text) or self._typing_body_start is not None
            legacy_log = self._typing_body_start is not None
            self._typing_text = ""
            self._typing_index = 0
            self._typing_h1_pushed = 0
            self._typing_speech_sync = False
            self._typing_speech_duration_ms = None
            self._typing_speech_start = None
            self._typing_body_start = None
            self._typing_render_markdown = False
            if legacy_log:
                self._append_trailing_blank_line()
                self._scroll_log_to_bottom()
            if had_body:
                self.typing_finished.emit()
            return

        if self._typing_speech_sync and self._typing_speech_duration_ms:
            if self._typing_speech_start is None:
                self._typing_speech_start = time.monotonic()
            elapsed_ms = (time.monotonic() - self._typing_speech_start) * 1000.0
            target_index = typing_target_index(
                limit,
                elapsed_ms,
                self._typing_speech_duration_ms,
            )
            if target_index <= self._typing_index:
                return
            # TTS 타임라인을 따르되 한 틱에 너무 많이 점프하지 않게 제한
            self._typing_index = min(
                target_index,
                self._typing_index + TYPING_SPEECH_MAX_CHARS_PER_TICK,
            )
        else:
            interval, chars = plain_typing_step()
            if self._typing_timer.interval() != interval:
                self._typing_timer.setInterval(interval)
            self._typing_index = min(
                limit,
                self._typing_index + chars,
            )

        self._push_typing_h1_delta()
        if self._typing_body_start is not None:
            self._replace_typing_body()
            self._scroll_log_to_bottom()

    def _on_wiki_quote_pasted(self, quote: object) -> None:
        from iris.knowledge.wiki_quote import WikiQuote

        if isinstance(quote, WikiQuote):
            self._input_area.wiki_quote_strip.add_quote(quote)
            self._input_area.sync_height_to_contents()
            self._on_input_changed()

    def _composer_can_send(self) -> bool:
        if self._generating or self._presenting:
            return True
        has_text = bool(self._input.text().strip())
        has_files = bool(self._input_area.attachment_strip.paths())
        has_quotes = bool(self._input_area.wiki_quote_strip.quotes())
        return has_text or has_files or has_quotes

    def _on_input_changed(self) -> None:
        self._input_area.sync_height_to_contents()
        self._input_area.input_bar.send_button.setEnabled(self._composer_can_send())
        self._refresh_app_mention_popup()
        if self._input.toPlainText().strip():
            self.composing.emit()

    def _app_directory_store(self):
        from iris.apps.directory import AppDirectory

        store = getattr(self, "_app_directory", None)
        if store is None:
            store = AppDirectory()
            self._app_directory = store
        return store

    def _refresh_app_mention_popup(self) -> None:
        from iris.apps.mention import active_app_mention_span, mention_candidates

        popup = getattr(self, "_app_mention_popup", None)
        if popup is None:
            return
        text = self._input.toPlainText()
        cursor = self._input.textCursor().position()
        span = active_app_mention_span(text, cursor)
        if span is None:
            popup.hide()
            return
        _start, _end, query = span
        entries = mention_candidates(self._app_directory_store(), query)
        if not entries:
            popup.hide()
            return
        popup.set_entries(entries)
        popup.place_above(self._input)

    def insert_app_mention(self, app_id: str) -> str:
        """Replace the active `@app` span with `@app:<id> `. Returns the inserted token."""
        from iris.apps.mention import apply_app_mention

        clean_id = (app_id or "").strip()
        token = f"@app:{clean_id} "
        text = self._input.toPlainText()
        cursor = self._input.textCursor().position()
        new_text, new_cursor = apply_app_mention(text, cursor, clean_id)
        self._input.setPlainText(new_text)
        cur = self._input.textCursor()
        cur.setPosition(new_cursor)
        self._input.setTextCursor(cur)
        self._input.setFocus()
        popup = getattr(self, "_app_mention_popup", None)
        if popup is not None:
            popup.hide()
        self._on_input_changed()
        return token

    def _on_app_mention_chosen(self, entry: object) -> None:
        app_id = str(getattr(entry, "id", "") or "").strip()
        if app_id:
            self.insert_app_mention(app_id)

    def _open_app_mentions_from_text(self, text: str) -> bool:
        """On send: open the first resolved `@app:<id>` via the directory host path."""
        from iris.apps.mention import resolve_app_mentions

        entries = resolve_app_mentions(text, self._app_directory_store())
        if not entries:
            return False
        return bool(self._open_directory_app(entries[0]))

    def _refresh_stop_mode(self) -> None:
        """생성 중 또는 타이핑 제시 중이면 정지 버튼."""
        on = self._generating or self._presenting
        btn = self._input_area.input_bar.send_button
        btn.set_stop_mode(on)
        btn.setEnabled(self._composer_can_send())

    def set_generating(self, active: bool) -> None:
        """생성 중이면 전송 화살표 → 정지 네모. 클릭 시 stop_clicked."""
        self._generating = bool(active)
        self._refresh_stop_mode()

    def set_presenting(self, active: bool) -> None:
        """답변 타이핑 중에도 정지 버튼을 유지한다."""
        self._presenting = bool(active)
        self._refresh_stop_mode()

    def is_generating(self) -> bool:
        return self._generating

    def is_presenting(self) -> bool:
        return self._presenting

    def _on_submit_or_stop(self) -> None:
        if self._generating or self._presenting:
            self.stop_clicked.emit()
            return
        self._emit_send()

    def _emit_send(self) -> None:
        paths = self._input_area.attachment_strip.take_paths()
        quotes = self._input_area.wiki_quote_strip.take_quotes()
        t = self._input.text().strip()
        if not t and not paths and not quotes:
            return
        if t:
            self._open_app_mentions_from_text(t)
        from iris.ui.chat.composer_attachments import chip_fs_path

        attachments = [str(chip_fs_path(p, workspace_root=self._workspace_root) or p) for p in paths]
        payload = format_quotes_for_model(quotes, t)
        from iris.runtime.attachment_context import trace
        trace(
            "composer_send",
            paths=attachments,
            text_chars=len(payload),
            wiki_quotes=len(quotes),
        )
        popup = getattr(self, "_app_mention_popup", None)
        if popup is not None:
            popup.hide()
        self._input.clear()
        self._input_area.sync_height_to_contents()
        self.send_clicked.emit(payload, attachments)


if __name__ == "__main__":
    import sys

    from PyQt6.QtWidgets import QApplication, QVBoxLayout

    app = QApplication(sys.argv)
    host = QWidget()
    host.resize(480, 520)
    lay = QVBoxLayout(host)
    panel = ChatPanel()
    lay.addWidget(panel, 1)
    host.show()
    app.processEvents()
    inp = panel._input
    area = panel._input_area
    h0, a0 = inp.height(), area.height()
    inp.setPlainText("a\nb\nc\nd")
    app.processEvents()
    assert inp.height() > h0, (h0, inp.height())
    assert area.height() > a0, (a0, area.height())
    inp.setPlainText("가" * 200)
    app.processEvents()
    assert inp.height() > h0
    print("chat_panel composer grow ok", h0, "->", inp.height(), "area", a0, "->", area.height())
