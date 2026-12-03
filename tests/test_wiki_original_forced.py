"""PDF/URL wiki saves must leave an on-disk original beside the note."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from iris.knowledge.iris_wiki import IrisWiki
from iris.knowledge.wiki_original import (
    first_page_png,
    require_original,
    split_note_view,
    store_original,
    viewer_local_path,
)
from iris.knowledge.wiki_save_intent import extract_source_candidates


def _tiny_pdf(path: Path) -> None:
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=200, height=200)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
    )
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 10 100 Td (Forced original) Tj ET")
    page[NameObject("/Contents")] = stream
    writer.write(path)


class WikiOriginalForcedTests(unittest.TestCase):
    def test_document_saves_do_not_bypass_model(self):
        from iris.ui.window.main_window import MainWindow
        self.assertFalse(hasattr(MainWindow, "_try_local_wiki_save"))

    def test_require_original_copies_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdf = root / "paper.pdf"
            _tiny_pdf(pdf)
            wiki = IrisWiki(docs_root=root / "docs", user_root=root / "wiki")
            path, rel = wiki.write_inbox_note("paper", "## 전체 요약\n\nx\n\n## 핵심 개념\n\ny\n\n## 원본\n\nz\n")
            asset = require_original(path, kind="pdf", source=str(pdf))
            self.assertTrue(asset.endswith("original.pdf"))
            text = path.read_text(encoding="utf-8")
            top, marker = split_note_view(text)
            self.assertEqual(marker, asset)
            self.assertNotIn("## 원본", top)
            self.assertTrue((path.parent / asset).is_file())

    def test_require_original_raises_when_pdf_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wiki = IrisWiki(docs_root=root / "docs", user_root=root / "wiki")
            path, _rel = wiki.write_inbox_note("missing", "body")
            with self.assertRaises(ValueError):
                require_original(path, kind="pdf", source=str(root / "nope.pdf"))

    def test_silent_store_without_require_leaves_gap(self):
        """Regression lock: bare store_original must not be the only call site for docs."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdf = root / "paper.pdf"
            _tiny_pdf(pdf)
            note = root / "note.md"
            note.write_text("# t\n", encoding="utf-8")
            # missing kind still returns empty — callers must use require_original for docs
            self.assertEqual(store_original(note, kind="other", source=str(pdf)), "")

    def test_parse_pdf_attachment_is_document_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "a.pdf"
            _tiny_pdf(pdf)
            sources = extract_source_candidates("", [str(pdf)])
            self.assertEqual(sources, [str(pdf.resolve())])

    def test_viewer_stages_non_ascii_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hangul = root / "초파리"
            hangul.mkdir()
            pdf = hangul / "원본.pdf"
            _tiny_pdf(pdf)
            staged = viewer_local_path(pdf)
            self.assertTrue(str(staged).isascii())
            self.assertTrue(staged.is_file())
            self.assertEqual(staged.stat().st_size, pdf.stat().st_size)
            mtime_before = staged.stat().st_mtime
            again = viewer_local_path(pdf)
            self.assertEqual(again, staged)
            self.assertEqual(again.stat().st_mtime, mtime_before)

    def test_first_page_png(self):
        try:
            import pymupdf
        except ImportError:
            self.skipTest("pymupdf missing")
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "page.pdf"
            doc = pymupdf.open()
            doc.new_page(width=200, height=200)
            doc.save(str(pdf))
            doc.close()
            png = first_page_png(pdf)
            self.assertTrue(png and png[:4] == b"\x89PNG")
            self.assertIsNone(first_page_png(Path(tmp) / "missing.pdf"))



if __name__ == "__main__":
    unittest.main()
