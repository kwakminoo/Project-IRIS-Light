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


def test_synced_product_skill_wins_over_legacy_duplicate(tmp_path, monkeypatch):
    from iris.ui.chat import skill_mcp_dialogs
    for folder, text in (("iris-agent", "old task routing"), ("iris-control", "current tool contract")):
        path = tmp_path / "skills" / folder / "iris-work-start" / "SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text(text, encoding="utf-8")
    monkeypatch.setattr(skill_mcp_dialogs, "iris_agent_root", lambda: tmp_path)
    rows = skill_mcp_dialogs.list_iris_agent_skills(limit=None)
    assert len(rows) == 1
    assert rows[0][2].read_text(encoding="utf-8") == "current tool contract"


def test_completion_policy_requires_an_available_report_capability():
    from iris.engine._sidecar_main import _tool_result_policy
    for benchmark in (False, True):
        assert "todo_list operation=report" not in _tool_result_policy({"allowed_actions": ["benchmark:lookup"], "benchmark": benchmark})
        assert "todo_list operation=report" in _tool_result_policy({"allowed_actions": ["todo.manage"], "benchmark": benchmark})
    assert "todo_list operation=report" in _tool_result_policy({})
