"""Safety contracts for the isolated Phase 04 live validation runner."""
from pathlib import Path

import pytest

from scripts.validate_wave19_entry import confined, safe_python


def test_fixture_cannot_touch_user_files(tmp_path):
    assert confined(tmp_path, "example.py") == tmp_path / "example.py"
    for path in ("../outside.py", str(tmp_path.parent / "outside.py")):
        with pytest.raises(ValueError):
            confined(tmp_path, path)


def test_fixture_executes_only_bounded_python_examples():
    safe_python("for i in range(3):\n    print(i)\n")
    for text in ("import os", "open('user.txt','w')", "exec('print(1)')", "while True: pass", "print.__call__(1)"):
        with pytest.raises(ValueError):
            safe_python(text)
