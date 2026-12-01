import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

import pytest

from iris.context_budget import input_budget
from iris.engine._sidecar_main import _instrument_ollama_context
from iris.runtime.benchmark_profile import capture_profile, verify_profile


def test_benchmark_generation_reserve_reduces_input_budget():
    assert input_budget(65536, generation_tokens=16384) == 47104
    assert input_budget(65536, generation_tokens=32768) == 30720


def test_profile_captures_and_verifies_generation_above_general_cap():
    class Client:
        def _get_json(self, path):
            return {"version": "0.40.15"}
        def list_models(self):
            return [SimpleNamespace(name="gpt-oss:20b", digest="sha256:abc")]
        def show_model(self, model):
            return {"details": {"quantization_level": "MXFP4"}}
        def context_window_layers(self, model, metadata=None):
            return SimpleNamespace(effective_loaded=65536, safe_usable_budget=65536,
                                   advertised=131072)

    client = Client()
    kwargs = dict(model="gpt-oss:20b", kv_cache="f16", concurrency=1,
                  max_model_calls=8, max_tool_calls=0, max_seconds=120)
    profile = capture_profile(client, **kwargs, max_generation_tokens=16384)
    assert profile["max_generation_tokens"] == 16384
    verify_profile(client, profile)
    with pytest.raises(ValueError, match="generation"):
        capture_profile(client, **kwargs, max_generation_tokens=65536)


def test_provider_uses_benchmark_reserve_for_wire_and_overflow_gate():
    metadata = ModuleType("agent.model_metadata")
    metadata.estimate_messages_tokens_rough = lambda rows: 0
    estimate = [47000]
    metadata.estimate_request_tokens_rough = lambda rows, tools=None: estimate[0] if rows else 0
    agent = SimpleNamespace(_build_api_kwargs=lambda: {"model": "gpt-oss:20b", "messages": [{}]},
                            _iris_ollama_client=SimpleNamespace(loaded_context_length=lambda _: 65536))
    profile = {"allocated_context": 65536, "max_generation_tokens": 16384,
               "max_model_calls": 3, "max_total_generation_tokens": 49152,
               "max_seconds": 120}
    with patch.dict(sys.modules, {"agent": ModuleType("agent"), "agent.model_metadata": metadata}):
        _instrument_ollama_context(agent, {"model": "gpt-oss:20b", "messages": []},
                                   65536, True, "high", profile)
        assert agent._build_api_kwargs()["max_tokens"] == 16384
        estimate[0] = 48000
        with pytest.raises(RuntimeError, match="context window exceeded"):
            agent._build_api_kwargs()
