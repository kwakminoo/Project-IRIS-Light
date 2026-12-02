"""Phase 03 contracts: active context controls, request effort, benchmark isolation."""

from iris.runtime.chat_context import active_messages, compact, context_settings, reset, set_auto_compact
from iris.runtime.chat_session import ChatSession
from iris.storage.database import Database
from iris.ui.widgets.context_ring import context_tooltip, estimate_messages_tokens
from iris.engine.types import CancelToken, ChatTranscript, IrisAgentInferenceTarget, StatelessTurn
from iris.engine.runtime import Engine
from iris.runtime.benchmark_profile import capture_profile, verify_profile, isolated_turn, assert_profile_ready


def test_reasoning_effort_reaches_sidecar_wire():
    import io
    import json
    from types import SimpleNamespace

    source = object.__new__(Engine)
    turn = StatelessTurn(ChatTranscript.parse([{"role": "user", "content": "hi"}]),
                         IrisAgentInferenceTarget(model="gpt-oss:20b", provider="ollama", ollama=True),
                         CancelToken(), reasoning_effort="high")
    child = SimpleNamespace(stdin=io.StringIO())
    source._write_turn(child, turn)
    assert json.loads(child.stdin.getvalue())["reasoning_effort"] == "high"


def test_context_controls_are_per_chat_and_tooltip_is_honest(tmp_path):
    db = Database(tmp_path / "iris.db")
    chat = ChatSession(db)
    first = chat.conversation_id
    for i in range(5):
        chat.record("user", "question " + str(i) + " x" * 40)
        chat.record("assistant", "answer " + str(i) + " y" * 40)
    set_auto_compact(db, first, False)
    assert context_settings(db, first) == (False, 0)
    assert not compact(db, first, 500, estimate_messages_tokens, force=True)
    assert context_settings(db, first) == (False, 0)
    second = chat.start_new(force=True)
    assert context_settings(db, second) == (True, 0)
    assert active_messages(db, second) == []
    tip = context_tooltip(model="gpt-oss:20b", effort="medium", used=120,
                          window=4096, advertised=131072, requested=None,
                          allocated=None, reserve=1024, summary=20,
                          memory=None, auto_compact=False, compact_count=1)
    assert "추정" in tip and "확인 불가" in tip
    assert "전체 컨텍스트" in tip and "입력 예산" in tip
    reset(db, first)
    assert context_settings(db, first) == (False, 0)
    assert active_messages(db, first) == []


def test_benchmark_profile_freezes_observed_runtime_and_reports_drift():
    import pytest
    from types import SimpleNamespace

    class Client:
        def _get_json(self, path):
            assert path == "/api/version"
            return {"version": "0.40.15"}
        def list_models(self):
            return [SimpleNamespace(name="gpt-oss:20b", digest="sha256:abc")]
        def show_model(self, model):
            return {"details": {"quantization_level": "MXFP4"}, "model_info":
                    {"gpt-oss.context_length": 131072}, "parameters": "num_ctx 4096"}
        def context_window_layers(self, model, metadata=None):
            return SimpleNamespace(effective_loaded=4096, safe_usable_budget=4096,
                                   advertised=131072)

    client = Client()
    profile = capture_profile(client, model="gpt-oss:20b", kv_cache="f16",
                              concurrency=1, max_model_calls=8, max_tool_calls=0,
                              max_seconds=120)
    assert profile["reasoning_effort"] == "high"
    assert profile["allocated_context"] == 4096
    assert profile["model_digest"] == "sha256:abc"
    verify_profile(client, profile)
    import pytest
    with pytest.raises(RuntimeError, match="KV Cache"):
        assert_profile_ready(profile)
    client.context_window_layers = lambda *a, **k: SimpleNamespace(
        effective_loaded=2048, safe_usable_budget=2048, advertised=131072)
    with pytest.raises(RuntimeError, match="allocated_context"):
        verify_profile(client, profile)


def test_benchmark_turn_is_one_problem_with_no_tools_or_history():
    from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
    target = IrisAgentInferenceTarget(model="gpt-oss:20b", provider="ollama",
                                      base_url="http://127.0.0.1:11434/v1", ollama=True)
    profile = {"profile_version": 2, "model": "gpt-oss:20b",
               "model_digest": "sha256:fixture", "ollama_version": "fixture",
               "quantization": "MXFP4", "iris_code_version": "fixture",
               "allocated_context": 4096,
               "max_generation_tokens": 1024, "reasoning_effort": "high",
               "max_model_calls": 8, "max_seconds": 120, "max_tool_calls": 0,
               "kv_cache": "f16", "kv_cache_source": "operator_verified",
               "concurrency": 1, "concurrency_source": "operator_verified",
               "temperature_supported": False, "seed_supported": False,
               "compression_policy": "off", "top_p": 1.0,
               "top_p_status": "verified", "top_k_status": "unsupported_v1",
               "other_sampling_status": "verified",
               "sampling_evidence": "fixture backend trace", "max_total_generation_tokens": 8192,
               "run_budget_source": "enforced_adapter"}
    a = isolated_turn("problem A answer", target, profile)
    b = isolated_turn("problem B", target, profile)
    assert a.session_id != b.session_id
    assert a.allowed_actions == frozenset() and b.allowed_actions == frozenset()
    assert a.reasoning_effort == b.reasoning_effort == "high"
    assert "problem A" not in str(b.transcript)
    assert b.benchmark is True
    import io
    import json
    from types import SimpleNamespace
    child = SimpleNamespace(stdin=io.StringIO())
    Engine._write_turn(object.__new__(Engine), child, b)
    wire = json.loads(child.stdin.getvalue())
    assert wire["benchmark"] is True and wire["allowed_actions"] == []
    assert wire["messages"] == [{"role": "user", "content": "problem B"}]
    assert "mcp_bindings" not in wire


def test_benchmark_execution_record_stays_out_of_wiki_and_preserves_metrics(tmp_path):
    from iris.storage.execution_history import ExecutionHistory

    class Wiki:
        def resolve_user_note(self, *args):
            raise AssertionError("benchmark result must not enter Wiki")

    db = Database(tmp_path / "iris.db")
    store = ExecutionHistory(db, Wiki())
    assert store.start("bench-1", conversation_id=0, session_id="bench-1",
                       request="problem", model="gpt-oss:20b", provider="ollama",
                       source="benchmark")
    assert store.event("bench-1", "benchmark_metrics", {
        "input_tokens": 12, "generated_tokens": 7,
        "reasoning_tokens": None, "reasoning_tokens_separable": False,
        "model_calls": 1, "tool_calls": 0, "duration_ms": 333,
        "compacted": False, "token_limit_exceeded": False,
        "termination_reason": "stop", "error_reason": None,
        "task_completed": True,
    })
    metrics = store.events("bench-1")[-1]["payload"]
    assert metrics["input_tokens"] == 12
    assert metrics["reasoning_tokens"] is None
    assert metrics["reasoning_tokens_separable"] is False
    assert metrics["token_limit_exceeded"] is False
    assert store.finish("bench-1", "success", "answer")
    assert store.list_runs() == []
    assert store.list_runs(include_benchmark=True)[0]["training_eligible"] is False


def test_benchmark_provider_request_rejects_context_drift_and_extra_call():
    import sys
    from types import ModuleType, SimpleNamespace
    from unittest.mock import patch
    import pytest
    from iris.engine._sidecar_main import _instrument_ollama_context

    metadata = ModuleType("agent.model_metadata")
    metadata.estimate_messages_tokens_rough = lambda rows: 10
    metadata.estimate_request_tokens_rough = lambda rows, tools=None: 10
    agent = SimpleNamespace(_build_api_kwargs=lambda: {"model": "gpt-oss:20b", "messages": []},
                            _iris_ollama_client=SimpleNamespace(loaded_context_length=lambda _: 4096))
    profile = {"allocated_context": 4096, "max_generation_tokens": 1024,
                   "max_model_calls": 1, "max_total_generation_tokens": 1024,
                   "max_seconds": 120, "temperature": 0.0,
                   "temperature_supported": True, "seed": 7, "seed_supported": True,
                   "top_p": 0.9, "top_p_status": "verified"}
    with patch.dict(sys.modules, {"agent": ModuleType("agent"), "agent.model_metadata": metadata}):
        _instrument_ollama_context(agent, {"model": "gpt-oss:20b", "messages": []},
                                   4096, True, "high", profile)
        request = agent._build_api_kwargs()
        assert request["max_tokens"] == 1024
        assert request["top_p"] == 0.9
        assert request["reasoning_effort"] == "high"
        with pytest.raises(RuntimeError, match="model call budget"):
            agent._build_api_kwargs()


def test_gauge_reads_active_chat_again_after_switch_and_compaction(tmp_path):
    from types import SimpleNamespace
    from iris.ui.window.main_window import MainWindow

    db = Database(tmp_path / "iris.db")
    chat = ChatSession(db)
    first = chat.conversation_id
    for i in range(5):
        chat.record("user", "first " + str(i) + " x" * 50)
        chat.record("assistant", "answer " + str(i) + " y" * 50)
    second = chat.start_new(force=True)
    chat.record("user", "second")
    seen = []
    ring = SimpleNamespace(current_model=lambda: "gpt-oss:20b",
                           set_context_usage=lambda *a, **k: seen.append((a, k)))
    window = SimpleNamespace(
        _db=db, _conversation_id=first, _chat=ring,
        _context_layers_for=lambda _: None, _context_limit_for=lambda _: 4096,
        _reasoning_effort_for=lambda _: "medium",
        _use_hermes_backend=lambda: True,
        _chat_messages_with_project_context=lambda **_: active_messages(db, window._conversation_id),
    )
    MainWindow._refresh_context_gauge(window)
    before = seen[-1][0][0]
    assert not compact(db, first, 500, estimate_messages_tokens, force=True)
    MainWindow._refresh_context_gauge(window)
    assert seen[-1][0][0] == before
    assert "0회" in seen[-1][1]["details"]
    window._conversation_id = second
    MainWindow._refresh_context_gauge(window)
    assert seen[-1][0][0] == estimate_messages_tokens(active_messages(db, second))
    assert "0회" in seen[-1][1]["details"]


def test_disabled_auto_compact_does_not_prune_provider_history():
    import sys
    from types import ModuleType, SimpleNamespace
    from unittest.mock import patch
    from iris.engine._sidecar_main import _instrument_ollama_context

    metadata = ModuleType("agent.model_metadata")
    metadata.estimate_messages_tokens_rough = lambda rows: sum(len(row.get("content", "")) for row in rows)
    metadata.estimate_request_tokens_rough = lambda rows, tools=None: metadata.estimate_messages_tokens_rough(rows)
    rows = [{"role": "tool", "content": "old result " * 25, "tool_call_id": "old"},
            {"role": "tool", "content": "recent", "tool_call_id": "recent"},
            {"role": "user", "content": "question"}]
    agent = SimpleNamespace(_build_api_kwargs=lambda: {"model": "gpt-oss:20b", "messages": rows})
    with patch.dict(sys.modules, {"agent": ModuleType("agent"), "agent.model_metadata": metadata}):
        _instrument_ollama_context(agent, {"model": "gpt-oss:20b", "messages": [],
                                            "auto_compact": False}, 500, True)
        assert agent._build_api_kwargs()["messages"] == rows


def test_small_loaded_window_marks_and_bounds_large_user_identity():
    from iris.engine._sidecar_main import _bounded_identity
    soul = "name and language\n" + "x" * 9000 + "\nfinal safety rule"
    small = _bounded_identity(soul, 4096)
    assert len(small) < 2300
    assert "identity shortened" in small
    assert "name and language" in small and "final safety rule" in small
    assert _bounded_identity(soul, 65536) == soul


def test_benchmark_agent_suppresses_user_home_context_files():
    from iris.engine._sidecar_main import _agent_context_flags
    flags = _agent_context_flags(benchmark=True, gateway=False)
    assert flags == {"skip_memory": True, "skip_context_files": True,
                     "load_soul_identity": False}
