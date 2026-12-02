"""Qt test-session bootstrap; must run before any test creates QApplication."""

import sys
from pathlib import Path

import pytest

from iris.ui.qt_bootstrap import ensure_qt_webengine_ready


ensure_qt_webengine_ready()

from PyQt6.QtWidgets import QApplication


_APP = QApplication.instance() or QApplication(sys.argv)


# File groups reuse existing tests; mixed-layer files keep their original cases.
_GROUPS = {
    "fast": {"test_test_architecture", "test_wave19_document_intelligence", "test_core_self_checks",
             "test_wave17_control_surface", "test_wave18_tool_surface_compact", "test_iris_engine_types",
             "test_iris_engine_turn_pipe", "test_user_turn_dispatcher", "test_hermes_workers_engine"},
    "documents": {"test_wave19_document_intelligence", "test_document_contracts", "test_attachment_store",
                  "test_attachment_pipeline", "test_wave18_document_reliability", "test_core_self_checks"},
    "product": {"test_document_product_flow", "test_ide_chat_attachments", "test_workspace_chat",
                "test_attachment_pipeline", "test_execution_history_ui_v2", "test_chat_message_parts_persist"},
    "impact": {"test_attachment_store", "test_wave18_hotfix3_phase02", "test_wave18_hotfix3_phase03",
               "test_wave18_hotfix2_provider_e2e", "test_execution_capture_v2", "test_execution_history_v2",
               "test_execution_management_v2", "test_execution_store_v2", "test_execution_history",
               "test_routine_execution_history", "test_wave17_native_gateway", "test_iris_engine_approval",
               "test_browser_registry_sync", "test_browser_intent", "test_email_list_paging",
               "test_wiki_save_flow", "test_wiki_selected_model", "test_chat_projects",
               "test_core_self_checks", "test_wave18_context_effective", "test_wave19_hotfix_phase02"},
}


def pytest_collection_modifyitems(items):
    for item in items:
        if item.name in {"test_live_gateway_owned_model", "test_live_local_model_reads_document_via_owned_engine", "test_live_document_project_files_and_execution"}:
            item.add_marker(pytest.mark.live)
            continue
        for group, files in _GROUPS.items():
            if Path(item.path).stem in files:
                item.add_marker(getattr(pytest.mark, group))
        if item.name in {"test_behavior_gate_rejects_reintroduced_early_exit", "test_retired_compatibility_never_executes_or_exposes_parser"}:
            item.add_marker(pytest.mark.fast)
