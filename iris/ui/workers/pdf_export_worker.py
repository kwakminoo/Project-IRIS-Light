"""PDF 저장 — UI 스레드 밖에서 자식 프로세스를 기다린다."""

from __future__ import annotations

from pathlib import Path
from threading import Event

from PyQt6.QtCore import QThread, pyqtSignal


class PdfExportWorker(QThread):
    finished_ok = pyqtSignal(str)
    finished_err = pyqtSignal(str)

    def __init__(self, text: str, dest: Path, parent=None) -> None:
        super().__init__(parent)
        self._text = text
        self._dest = dest
        self._cancel = Event()

    def request_cancel(self) -> None:
        self._cancel.set()

    def run(self) -> None:
        from iris.knowledge.pdf_export import save_pdf, trace

        try:
            result = save_pdf(self._text, self._dest, cancelled=self._cancel.is_set)
        except Exception as exc:  # noqa: BLE001
            if self._cancel.is_set():
                return
            trace(f"[PDF] generation failed: {exc}")
            trace("[PDF] worker finished")
            self.finished_err.emit(f"PDF 저장에 실패했습니다: {exc}")
            return
        trace("[PDF] worker finished")
        if self._cancel.is_set():
            return
        if result.get("ok"):
            self.finished_ok.emit(str(result.get("path") or ""))
            return
        self.finished_err.emit(str(result.get("error") or "PDF 저장에 실패했습니다."))
