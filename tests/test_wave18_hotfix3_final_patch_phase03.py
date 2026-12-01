"""Phase 03 entry gate: synthetic observation must not become formal scoring."""

import pytest

from iris.engine.types import IrisAgentInferenceTarget
from iris.runtime.benchmark_profile import assert_profile_ready, isolated_turn


def test_incomplete_profile_allows_isolated_observation_only():
    profile = {
        "profile_version": 2, "model": "gpt-oss:20b", "model_digest": "fixture",
        "ollama_version": "0.40.15", "quantization": "MXFP4", "iris_code_version": "fixture",
        "allocated_context": 32768, "kv_cache": "f16", "kv_cache_source": "operator_verified",
        "concurrency": 1, "concurrency_source": "operator_verified",
        "max_generation_tokens": 16384, "max_total_generation_tokens": 131072,
        "max_model_calls": 8, "max_tool_calls": 0, "max_seconds": 120,
        "reasoning_effort": "high", "compression_policy": "off",
        "temperature": 1.0, "temperature_supported": None,
        "seed": None, "seed_supported": None,
        "top_p": 1.0, "top_p_status": "documented_unverified",
        "run_budget_source": "planned_adapter_limits",
    }
    target = IrisAgentInferenceTarget("gpt-oss:20b", "ollama", "http://127.0.0.1:11434/v1", "ollama", ollama=True)
    turn = isolated_turn("synthetic item A", target, profile)
    second = isolated_turn("synthetic item B", target, profile)
    assert turn.benchmark and turn.allowed_actions == frozenset()
    assert turn.transcript.messages[0].content == "synthetic item A"
    assert second.session_id != turn.session_id
    assert "item A" not in str(second.transcript)
    with pytest.raises(RuntimeError, match="unverified|adapter"):
        assert_profile_ready(profile)
    with pytest.raises(RuntimeError, match="unverified|adapter"):
        isolated_turn("formal item", target, {**profile, "run_budget_source": "enforced_adapter"})
