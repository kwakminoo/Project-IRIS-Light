from types import SimpleNamespace

from iris.system.control_surface import ActionRegistry
from iris.ui.chat import skill_mcp_dialogs
from iris.ui.control_actions.learning import register_learning_actions


def test_approved_custom_skill_remains_visible_after_many_bundled_skills(tmp_path, monkeypatch):
    monkeypatch.setattr(skill_mcp_dialogs, "iris_agent_root", lambda: tmp_path)
    monkeypatch.setattr(skill_mcp_dialogs, "_sync_wiki_catalog", lambda: None)
    for index in range(81):
        folder = tmp_path / "skills" / "bundled" / f"a{index:03}"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(f"# a{index:03}\n", encoding="utf-8")

    registry = ActionRegistry()
    register_learning_actions(SimpleNamespace(), registry)
    registry.set_human_confirm(lambda _spec, _args: True)

    assert registry.invoke("skill.manage", {"operation": "create", "name": "iris-custom", "text": "Use the exact IRIS custom procedure."})["ok"]
    all_list = registry.invoke("skill.list", {})["result"]
    assert all_list["total"] == 82 and all_list["truncated"] is True
    assert len(all_list["skills"]) <= 20
    listed = registry.invoke("skill.list", {"query": "iris-custom"})["result"]["skills"]
    assert "iris-custom" in {row["name"] for row in listed}
    assert all("IRIS custom procedure" not in row.get("description", "") for row in listed)
    assert "IRIS custom procedure" in registry.invoke("skill.view", {"name": "iris-custom"})["result"]["text"]
    assert registry.invoke("skill.manage", {"operation": "disable", "name": "iris-custom"})["ok"]
    assert not registry.invoke("skill.view", {"name": "iris-custom"})["ok"]
    assert registry.invoke("skill.manage", {"operation": "enable", "name": "iris-custom"})["ok"]
    assert registry.invoke("skill.manage", {"operation": "update", "name": "iris-custom", "text": "Use the revised procedure."})["ok"]
    assert "revised procedure" in registry.invoke("skill.view", {"name": "iris-custom"})["result"]["text"]
    assert registry.invoke("skill.manage", {"operation": "remove", "name": "iris-custom"})["ok"]
    assert not registry.invoke("skill.view", {"name": "iris-custom"})["ok"]
    assert list((tmp_path / "archived-skills").glob("iris-custom-*/SKILL.md"))


def test_named_skill_view_is_not_capped_by_list_window(tmp_path, monkeypatch):
    monkeypatch.setattr(skill_mcp_dialogs, "iris_agent_root", lambda: tmp_path)
    monkeypatch.setattr(skill_mcp_dialogs, "_sync_wiki_catalog", lambda: None)
    for index in range(501):
        folder = tmp_path / "skills" / "bundled" / f"a{index:03}"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(f"# a{index:03}\n", encoding="utf-8")

    registry = ActionRegistry()
    register_learning_actions(SimpleNamespace(), registry)
    registry.set_human_confirm(lambda _spec, _args: True)
    assert registry.invoke("skill.manage", {"operation": "create", "name": "iris-custom", "text": "Use the exact procedure."})["ok"]
    listed = registry.invoke("skill.list", {})["result"]
    assert listed["total"] == 502
    assert listed["truncated"] is True
    assert "exact procedure" in registry.invoke("skill.view", {"name": "iris-custom"})["result"]["text"]
    assert registry.invoke("skill.manage", {"operation": "update", "name": "iris-custom", "text": "Updated exact procedure."})["ok"]
    assert "Updated exact procedure" in registry.invoke("skill.view", {"name": "iris-custom"})["result"]["text"]
    named = registry.invoke("skill.list", {"query": "iris-custom"})["result"]
    assert named["total"] == 1 and named["truncated"] is False


def test_skill_view_resource_normalizes_to_skill_md(tmp_path, monkeypatch):
    monkeypatch.setattr(skill_mcp_dialogs, "iris_agent_root", lambda: tmp_path)
    monkeypatch.setattr(skill_mcp_dialogs, "_sync_wiki_catalog", lambda: None)

    registry = ActionRegistry()
    register_learning_actions(SimpleNamespace(), registry)
    registry.set_human_confirm(lambda _spec, _args: True)
    assert registry.invoke("skill.manage", {"operation": "create", "name": "iris-custom", "text": "Ground truth marker."})["ok"]

    default_view = registry.invoke("skill.view", {"name": "iris-custom"})
    empty_view = registry.invoke("skill.view", {"name": "iris-custom", "resource": "   "})
    lowercase_view = registry.invoke("skill.view", {"name": "iris-custom", "resource": "skill.md"})
    basename_view = registry.invoke("skill.view", {"name": "iris-custom", "resource": "SKILL"})

    assert default_view["ok"] and empty_view["ok"] and lowercase_view["ok"] and basename_view["ok"]
    assert default_view["result"]["text"] == empty_view["result"]["text"]
    assert default_view["result"]["text"] == lowercase_view["result"]["text"]
    assert default_view["result"]["text"] == basename_view["result"]["text"]
