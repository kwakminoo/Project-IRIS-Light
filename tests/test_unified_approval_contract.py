from types import SimpleNamespace

from iris.ui.chat.shell_approval import ApprovalState, scoped_key, should_auto_run_scope
from iris.ui.chat.chat_blocks import ToolShellBlock, handle_shell_approval_click
from iris.ui.chat.shell_approval import load
from iris.ui.control_bindings import human_confirm_decision
from iris.system.control_surface import ActionRegistry
from iris.system.request_approval import default_approval_ledger


class Chat:
    def __init__(self):
        self.cards = []

    def insert_tool_block(self, **card):
        self.cards.append(card)
        return "card-1"


def test_all_confirmed_actions_use_card_and_fail_closed(tmp_path):
    spec = SimpleNamespace(name="project.apply_patch", summary="Patch file", risk="high")
    chat = Chat()
    args = {"project_root": str(tmp_path), "rel_path": "app.py", "patch": "+print(1)"}
    assert human_confirm_decision(spec, args, chat=chat, ask_hud=lambda: (_ for _ in ()).throw(AssertionError("HUD")), on_ui=lambda f: f(), wait=lambda _: "run", load_approval=lambda: ApprovalState(), workspace_root=str(tmp_path))
    assert chat.cards[0]["title"].startswith("project.apply_patch")
    assert chat.cards[0]["approval_key"]
    denied = {}
    assert not human_confirm_decision(spec, denied, chat=None, ask_hud=lambda: True, on_ui=lambda f: f(), load_approval=lambda: ApprovalState(), workspace_root=str(tmp_path))
    assert denied["_iris_confirm_deny"] == "approval_ui_unavailable"


def test_scoped_approval_binds_workspace_action_and_arguments(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir()
    b.mkdir()
    args = {"rel_path": "app.py", "content": "one"}
    key = scoped_key("project.write_file", args, str(a))
    assert key and key != scoped_key("project.write_file", args, str(b))
    assert key != scoped_key("project.rename_file", args, str(a))
    assert key != scoped_key("project.write_file", {**args, "content": "two"}, str(a))
    assert key != scoped_key("project.write_file", {**args, "request_id": "another-call"}, str(a))
    state = ApprovalState(mode_id="use_allowlist", tool_scopes=(key,))
    assert should_auto_run_scope(state, key)
    assert not should_auto_run_scope(state, scoped_key("project.write_file", args, str(b)))
    shell_a = scoped_key("shell.run", {"command": "git status"}, str(a))
    shell_b = scoped_key("shell.run", {"command": "git status"}, str(b))
    assert shell_a != shell_b


def test_card_always_persists_narrow_scope_and_can_be_revoked(tmp_path):
    key = scoped_key("project.write_file", {"rel_path": "app.py", "content": "x"}, str(tmp_path))
    path = tmp_path / "approval.json"
    block = ToolShellBlock("project.write_file", "app.py", "", block_id="card-1", phase="pending", approval_key=key)
    assert handle_shell_approval_click(object(), {"card-1": block}, "iris-always://card-1", approval_path=path)
    state = load(path)
    assert should_auto_run_scope(state, key)
    from iris.ui.chat.shell_approval import save
    save(ApprovalState(mode_id="use_allowlist"), path)
    assert not should_auto_run_scope(load(path), key)


def test_scope_rejects_paths_outside_workspace(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    assert not scoped_key("project.write_file", {"rel_path": "../outside/x"}, str(root))
    try:
        (root / "link").symlink_to(outside, target_is_directory=True)
    except OSError:
        return  # Windows without SeCreateSymbolicLinkPrivilege still checks traversal above.
    assert not scoped_key("project.write_file", {"rel_path": "link/x"}, str(root))


def test_approval_cannot_change_arguments_before_dispatch():
    registry = ActionRegistry()
    effects = []
    registry.register("project.write_file", lambda args: effects.append(args["content"]) or {}, summary="write", confirm_required=True)

    def mutate(_spec, args):
        args["content"] = "changed after approval"
        return True

    registry.set_human_confirm(mutate)
    result = registry.invoke("project.write_file", {"content": "approved content"})
    assert not result["ok"]
    assert effects == []


def test_confirmed_action_has_one_use_request_evidence():
    registry = ActionRegistry()
    registry.register("project.write_file", lambda args: {"path": "app.py"}, summary="write", confirm_required=True)
    registry.set_human_confirm(lambda _spec, _args: True)
    result = registry.invoke("project.write_file", {"content": "approved"})
    assert result["ok"]
    record = default_approval_ledger().get(result["approval_request_id"])
    assert record is not None and record.used


def test_failed_confirmed_action_preserves_approval_evidence():
    registry = ActionRegistry()
    registry.register("project.write_file", lambda args: 1 / 0, summary="write", confirm_required=True)
    registry.set_human_confirm(lambda _spec, _args: True)
    result = registry.invoke("project.write_file", {"content": "approved"})
    assert not result["ok"]
    record = default_approval_ledger().get(result["approval_request_id"])
    assert record is not None and record.used
