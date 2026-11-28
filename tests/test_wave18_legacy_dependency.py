"""W18-06 legacy setup must verify the Owned home it just configured."""

from iris.system import iris_agent_control_sync as sync


def test_terminal_policy_verifies_selected_owned_home(tmp_path, monkeypatch):
    reference = tmp_path / "reference"
    owned = tmp_path / "owned"
    reference.mkdir()
    owned.mkdir()
    (reference / "config.yaml").write_text("agent:\n  disabled_toolsets: []\n", encoding="utf-8")
    (owned / "config.yaml").write_text(
        "agent:\n  disabled_toolsets: [terminal, browser]\n", encoding="utf-8"
    )
    monkeypatch.setattr(sync, "iris_agent_home", lambda: reference)

    assert sync.verify_iris_agent_terminal_disabled(home=owned)[0] is True
    assert sync.verify_iris_agent_terminal_disabled()[0] is False
    assert sync.read_iris_agent_disabled_toolsets(home=owned) == ["terminal", "browser"]
    assert (reference / "config.yaml").read_text(encoding="utf-8").endswith("[]\n")


def test_control_sync_does_not_verify_or_write_reference_home(tmp_path, monkeypatch):
    reference = tmp_path / "reference"
    owned = tmp_path / "owned"
    state = tmp_path / "state"
    reference.mkdir()
    (reference / "config.yaml").write_text("agent:\n  disabled_toolsets: []\n", encoding="utf-8")
    monkeypatch.setattr(sync, "iris_agent_home", lambda: reference)
    monkeypatch.setattr(sync, "iris_state_dir", lambda: state)
    report = sync.sync_iris_control(repo=sync.project_root(), home=owned, audit_servers=False)
    assert any("disabled_toolsets verified" in message for message in report.messages)
    assert sync.read_iris_agent_disabled_toolsets(home=owned)[:2] == ["terminal", "browser"]
    assert (reference / "config.yaml").read_text(encoding="utf-8") == "agent:\n  disabled_toolsets: []\n"
