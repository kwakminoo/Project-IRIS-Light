from iris.knowledge.iris_wiki import IrisWiki
from iris.storage.database import Database
from iris.storage.execution_history import ExecutionHistory, ExecutionHistorySettings, load_execution_settings, save_execution_settings
from iris.ui.settings.history_failover_box import build_history_failover_box, save_history_failover


def test_storage_limit_setting_roundtrip(tmp_path):
    db = Database(tmp_path / "app.db")
    box = build_history_failover_box(db)
    assert box.execution_storage.value() == 2000
    box.execution_storage.setValue(123)
    save_history_failover(db, box)
    assert load_execution_settings(db).max_storage_mb == 123


def test_detail_pages_keep_long_payload_out_of_preview(tmp_path):
    from iris.ui.workspaces.obsidian_workspace_page import ExecutionDetailDialog

    db = Database(tmp_path / "app.db")
    wiki = IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki")
    store = ExecutionHistory(db, wiki)
    save_execution_settings(db, ExecutionHistorySettings(enabled=True))
    try:
        text = "A" * 100000 + "END_MARKER"
        assert store.start("run", conversation_id=1, session_id="s", request=text, model="m", provider="p")
        store.finish("run", "success", "done")
        preview = store.render_text("run")
        assert "END_MARKER" not in preview and "2,000" in preview
        dialog = ExecutionDetailDialog(store, "run")
        collected = dialog.body.toPlainText()
        while dialog.next_button.isEnabled():
            dialog.next_button.click()
            collected += dialog.body.toPlainText()
        assert "END_MARKER" in collected
        assert str(len(text)) in collected
        dialog.close()
    finally:
        store.close()


def test_delete_failure_is_visible_instead_of_crashing(monkeypatch):
    from types import SimpleNamespace
    from PyQt6.QtWidgets import QMessageBox
    from iris.ui.workspaces.obsidian_workspace_page import ObsidianWorkspacePage
    warnings = []
    page = ObsidianWorkspacePage()
    def fail(*args):
        raise PermissionError("private path must not reach the UI")
    page.set_execution_history(SimpleNamespace(delete=fail))
    page._current_rel = "user/history/executions/2026-12-02/run.md"
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args))
    page._delete_execution()
    assert warnings and "private path" not in str(warnings)
    assert page._current_rel
    page.close()
