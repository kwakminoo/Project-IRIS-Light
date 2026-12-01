"""Focused contracts for the Phase 02 call ledger and frozen benchmark settings."""

from types import SimpleNamespace

import pytest

from iris.engine._sidecar_main import _provider_call_record, _validate_benchmark_turn
from iris.runtime.benchmark_profile import assert_profile_ready
from iris.ui.widgets.context_ring import context_tooltip
from iris.storage.database import Database
from iris.storage.execution_history import ExecutionHistory


def _response(reason, output=3, *, raw_reason=None):
    response = SimpleNamespace(
        id="provider-7", model="gpt-oss:20b",
        usage=SimpleNamespace(prompt_tokens=5, completion_tokens=output),
        choices=[SimpleNamespace(finish_reason=reason, message=SimpleNamespace(tool_calls=[]))],
    )
    if raw_reason is not None:
        response._iris_provider_finish_reason = raw_reason
    return response


def test_per_call_finish_reason_and_token_limit_are_distinct():
    request = {"request_id": "turn-1", "session_id": "session-1", "call_index": 2,
               "model": "gpt-oss:20b", "reasoning_effort": "high", "max_tokens": 3}
    normal = _provider_call_record(request, _response("stop", 2), 0.5)
    capped = _provider_call_record(request, _response("length"), 0.6)
    unknown = _provider_call_record(request, _response("stop", raw_reason="unknown"), 0.7)
    assert normal["finish_reason"] == "stop" and normal["token_limit_reached"] is False
    assert capped["finish_reason"] == "length" and capped["token_limit_reached"] is True
    assert unknown["finish_reason"] == "unknown" and unknown["status"] != "completed"
    assert unknown["generated_tokens"] == 3 and unknown["reasoning_tokens"] is None
    assert normal["call_index"] == 2 and normal["elapsed_seconds"] == 0.5


def test_formal_profile_blocks_unknown_sampler_and_total_generation_budget():
    profile = {"profile_version": 2, "model_digest": "fixture",
               "ollama_version": "fixture", "quantization": "MXFP4",
               "iris_code_version": "fixture",
               "kv_cache": "f16", "kv_cache_source": "operator_verified",
               "concurrency": 1, "concurrency_source": "operator_verified",
               "temperature": 1.0, "temperature_supported": True,
               "seed": 7, "seed_supported": True, "compression_policy": "off",
               "reasoning_effort": "high", "allocated_context": 32768,
               "max_generation_tokens": 16384, "max_model_calls": 8,
               "max_tool_calls": 0, "max_seconds": 120}
    with pytest.raises(RuntimeError, match="sampling|generation"):
        assert_profile_ready(profile)


def test_context_tooltip_uses_displayed_generation_reserve():
    tip = context_tooltip(model="gpt-oss:20b", effort="high", used=100,
                          window=32768, advertised=131072, requested=None,
                          allocated=32768, reserve=16384, summary=0, memory=None,
                          auto_compact=True, compact_count=0)
    assert "15,260" in tip  # 32768 - 16384 - 1024 margin - 100 input


def test_benchmark_sidecar_rejects_memory_and_prior_problem():
    base = {"benchmark": True, "messages": [{"role": "user", "content": "problem B"}],
            "allowed_actions": [], "auto_compact": False, "mcp_bindings": []}
    _validate_benchmark_turn(base)
    with pytest.raises(ValueError, match="isolated"):
        _validate_benchmark_turn({**base, "messages": [
            {"role": "user", "content": "problem A"},
            {"role": "user", "content": "problem B"}]})
    with pytest.raises(ValueError, match="isolated"):
        _validate_benchmark_turn({**base, "mcp_bindings": [{"source_name": "external"}]})


def test_model_call_ledger_keeps_metrics_without_reasoning_text(tmp_path):
    class NoWiki:
        def resolve_user_note(self, *args):
            raise AssertionError("benchmark history must stay outside Wiki")
    store = ExecutionHistory(Database(tmp_path / "iris.db"), NoWiki())
    assert store.start("run1", conversation_id=0, session_id="session1",
                       request="task", model="gpt-oss:20b", provider="ollama", source="benchmark")
    record = _provider_call_record({"request_id": "turn1", "session_id": "session1",
                                    "call_index": 1, "max_tokens": 3, "reasoning_effort": "high"},
                                   _response("length"), 0.3)
    record["reasoning"] = "private chain"
    assert store.event("run1", "model_call", record)
    saved = store.events("run1")[-1]["payload"]
    assert saved["max_tokens"] == 3 and saved["token_limit_reached"] is True
    assert saved["finish_reason"] == "length" and saved["reasoning"] == "[withheld]"
