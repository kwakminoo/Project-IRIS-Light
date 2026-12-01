"""IDE mirror newline regression; Runtime log text stays untouched."""

from __future__ import annotations

import sys
from pathlib import Path

from test_ide_run_no_hang import _invoke_project_run


def test_mirror_newlines_across_chunks() -> None:
    from iris.system.terminal_output_mirror import (
        advance_output_cursor,
        terminal_display_newlines,
    )

    chunks = ["a\nb\r\nc\rd\r", "\ne\nf\r", "g\nh\r\n"]
    previous_cr = False
    displayed = ""
    for chunk in chunks:
        text, previous_cr = terminal_display_newlines(chunk, previous_cr=previous_cr)
        displayed += text
    assert displayed == "a\r\nb\r\nc\rd\r\ne\r\nf\rg\r\nh\r\n"
    assert terminal_display_newlines("", previous_cr=True) == ("", True)
    assert terminal_display_newlines("\n", previous_cr=True) == ("\n", False)
    assert terminal_display_newlines("\x1b[31mred\n", previous_cr=False)[0] == "\x1b[31mred\r\n"
    assert advance_output_cursor({"text": "a\nb", "offset": 4}, offset=4) == ("a\nb", 7)


def test_project_run_mirrors_both_streams_without_changing_logs(tmp_path: Path) -> None:
    script = tmp_path / "lines.py"
    script.write_text(
        "import sys\n"
        "print('out one')\nprint('out two')\n"
        "print('err one', file=sys.stderr)\n"
        "print('err two', file=sys.stderr)\n",
        encoding="utf-8",
    )
    writes: list[tuple[str, str]] = []

    def append(text: str, *, stream: str, **_kwargs: object) -> dict[str, object]:
        writes.append((stream, text))
        return {"appended": True, "via": "theia_terminal_write", "revealed": True}

    result = _invoke_project_run(
        str(tmp_path), append, command=f'"{sys.executable}" "{script}"', open_browser=False
    )
    assert result["ok"], result
    payload = result["result"]
    assert payload["exit_code"] == 0
    assert payload["ide_terminal"] == "ok"
    assert payload["stdout_len"] == len("out one\nout two\n")
    assert payload["stderr_len"] == len("err one\nerr two\n")
    assert Path(payload["stdout_ref"]).read_bytes() == b"out one\nout two\n"
    assert Path(payload["stderr_ref"]).read_bytes() == b"err one\nerr two\n"
    assert "".join(text for stream, text in writes if stream == "stdout") == "out one\r\nout two\r\n"
    assert "".join(text for stream, text in writes if stream == "stderr") == "err one\r\nerr two\r\n"
