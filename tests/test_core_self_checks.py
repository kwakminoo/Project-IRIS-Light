"""Discover existing safe self-checks; keep their assertions in one canonical place."""
import importlib

import pytest


@pytest.mark.parametrize("module,entry", [
    ("iris.ui._check_pdf_page_range", "main"),
    ("iris.knowledge._check_extraction_cache", "main"),
    ("iris.infrastructure._check_native_tool_hermes_disabled", "main"),
    ("iris.system._check_speaktools_single_authority", "main"),
    ("iris.system._check_gateway_legacy_isolated", "check_product_no_gateway_spawn_module"),
    ("iris.system._check_gateway_legacy_isolated", "check_supervisor_default_no_gateway"),
    ("iris.system._check_gateway_legacy_isolated", "check_sidecar_only_engine_source"),
    ("iris.system._check_gateway_legacy_isolated", "check_apply_env_to_hermes_script_retired"),
    ("iris.system._check_gateway_legacy_isolated", "check_sidecar_cleanup_is_owned"),
    ("iris.ui._check_calendar", "main"),
    ("iris.ui._check_calendar", "check_legacy_text_compat"),
])
def test_existing_self_check(module, entry):
    getattr(importlib.import_module(module), entry)()
