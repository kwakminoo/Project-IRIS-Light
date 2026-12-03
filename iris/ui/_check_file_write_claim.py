"""파일 쓰기 환각 방지 — 경로·펜스·완료 게이트·사진 파이프.

  .venv\\Scripts\\python.exe -m iris.ui._check_file_write_claim
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from iris.system.project_ops import (
    code_fence_body_start,
    extract_first_code_block,
    utf8_content_matches,
    write_project_file,
)
from iris.ui.chat.at_path_refs import extract_at_path_refs, normalize_at_path, resolve_at_kind



class AtPathTests(unittest.TestCase):
    def test_normalize_drive_without_separator(self) -> None:
        if sys.platform != "win32":
            self.assertEqual(normalize_at_path("c:Users/kwakm/Desktop/foo"), "c:Users/kwakm/Desktop/foo")
            return
        self.assertEqual(
            normalize_at_path("c:Users/kwakm/Desktop/foo"),
            "c:\\Users\\kwakm\\Desktop\\foo",
        )
        self.assertEqual(normalize_at_path("c:\\Users\\kwakm\\Desktop\\foo"), "c:\\Users\\kwakm\\Desktop\\foo")
        self.assertEqual(normalize_at_path("c:/Users/kwakm/Desktop/foo"), "c:/Users/kwakm/Desktop/foo")
        self.assertEqual(normalize_at_path("mcp:foo"), "mcp:foo")

    def test_file_folder_missing_and_mcp(self) -> None:
        with tempfile.TemporaryDirectory(prefix="iris-at-") as td:
            root = Path(td)
            folder = root / "pack"
            folder.mkdir()
            existing = root / "note.txt"
            existing.write_text("hi", encoding="utf-8")
            self.assertEqual(resolve_at_kind(str(existing))["kind"], "file")
            self.assertEqual(resolve_at_kind(str(folder))["kind"], "folder")
            parent = root / "search"
            parent.mkdir()
            (parent / "alpha notes").mkdir()
            missing = resolve_at_kind(str(parent / "alpha"), search_roots=[str(parent)])
            self.assertEqual(missing["kind"], "missing")
            self.assertLessEqual(len(missing["candidates"]), 5)
            self.assertTrue(any(Path(c).name == "alpha notes" for c in missing["candidates"]))
            self.assertEqual(resolve_at_kind("mcp:foo")["kind"], "missing")
            self.assertEqual(resolve_at_kind("mcp:foo")["candidates"], [])
            self.assertEqual(extract_at_path_refs("봐 @mcp:foo"), [])
            if sys.platform == "win32":
                full = str(existing.resolve())
                mangled = f"{full[0]}:{full[2:].lstrip(chr(92)).replace(chr(92), '/')}"
                hit = resolve_at_kind(mangled)
                self.assertEqual(hit["kind"], "file")
                self.assertEqual(Path(hit["path"]).resolve(), existing.resolve())


class CodeFenceTests(unittest.TestCase):
    def test_classic_and_glued_and_empty(self) -> None:
        classic = extract_first_code_block("```python\nprint(1)\n```")
        self.assertIsNotNone(classic)
        assert classic is not None
        self.assertEqual(classic["lang"], "python")
        self.assertEqual(classic["code"], "print(1)")
        glued = extract_first_code_block("```pythonimport cv2 as cv\nimg = 1\n```")
        self.assertIsNotNone(glued)
        assert glued is not None
        self.assertEqual(glued["lang"], "python")
        self.assertIn("import cv2 as cv", glued["code"])
        self.assertIn("img = 1", glued["code"])
        self.assertIsNone(extract_first_code_block("print(1)"))
        self.assertIsNone(extract_first_code_block("```python\n\n```"))
        self.assertIsNone(extract_first_code_block("``````"))
        opened = code_fence_body_start("```pythonimport cv2 as cv")
        self.assertIsNotNone(opened)
        assert opened is not None
        self.assertEqual(opened[0], "python")
        self.assertIsNone(code_fence_body_start("```python"))


class ExecutionEvidenceTests(unittest.TestCase):
    def test_file_readback_and_mismatch(self):
        from iris.engine.completion_validation import execution_result_error
        from iris.system.control_surface import ok_result, err_result
        with tempfile.TemporaryDirectory() as td:
            written = write_project_file(td, "kept.py", "print(1)\n")
            args = {"content": "print(1)\n"}
            result = ok_result("project.write_file", written)
            self.assertEqual(execution_result_error("project.write_file", args, result), "")
            path = Path(written["path"])
            path.write_text("mutated", encoding="utf-8")
            self.assertEqual(execution_result_error("project.write_file", args, result), "file_content_mismatch")
            path.unlink()
            self.assertEqual(execution_result_error("project.write_file", args, result), "file_missing")
            self.assertTrue(execution_result_error("project.write_file", args,
                err_result("project.write_file", "editor failed", written)))

    def test_explicit_image_code_parser(self):
        from iris.ui.chat.file_write_claim import extracted_code
        self.assertEqual(extracted_code("```python\nprint(1)\n```"), "print(1)")
        self.assertEqual(extracted_code("작성했습니다"), "")


if __name__ == "__main__":
    unittest.main()
