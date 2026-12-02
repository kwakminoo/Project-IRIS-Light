import pytest

from iris.benchmark.providers import validate_task, request_payload, clean_response


def profile():
    return {"model": "gpt-oss:20b", "model_digest": "abc", "allocated_context": 32768,
            "max_generation_tokens": 16384, "max_total_generation_tokens": 32768,
            "max_model_calls": 2, "max_tool_calls": 2, "max_seconds": 60,
            "temperature": 1.0, "top_p": 1.0, "seed": 123,
            "reasoning_effort": "high", "concurrency": 1, "compression_policy": "off"}


def test_only_local_fixed_model_and_explicit_tools_are_admitted():
    task = {"prompt": "task", "tools": [], "profile": profile(), "base_url": "http://127.0.0.1:11435"}
    validate_task(task)
    for bad in ["https://example.com", "http://127.0.0.1:11435@evil.test", "http://localhost/remote"]:
        with pytest.raises(ValueError):
            validate_task({**task, "base_url": bad})
    with pytest.raises(ValueError):
        validate_task({**task, "profile": {**profile(), "concurrency": 2}})


def test_sampling_and_budget_are_shared_and_reasoning_is_not_persisted():
    p = request_payload(profile(), [{"role": "user", "content": "task"}], [], 17)
    assert p["max_tokens"] == 17 and p["reasoning_effort"] == "high"
    assert (p["temperature"], p["top_p"], p["seed"]) == (1.0, 1.0, 123)
    value = {"choices": [{"message": {"content": "final", "reasoning": "secret"}}]}
    assert "secret" not in str(clean_response(value))
    assert value["choices"][0]["message"]["reasoning"] == "secret"


def test_official_worker_cannot_contact_external_services():
    import socket
    from iris.benchmark.providers import local_network_only
    with local_network_only(), socket.socket() as connection:
        with pytest.raises(PermissionError, match="external"):
            connection.connect(("api.openai.com", 443))


def test_tool_benchmark_profile_reuses_runtime_checks_without_relaxing_legacy_turns():
    import json
    from pathlib import Path
    from iris.runtime.benchmark_profile import assert_profile_runtime, assert_profile_observable
    p = json.loads(Path('docs/code-review/wave19/pilot-profile.json').read_text())
    assert_profile_runtime(p)
    with pytest.raises(RuntimeError, match='tool-free'):
        assert_profile_observable(p)
    with pytest.raises(RuntimeError, match='KV Cache'):
        assert_profile_runtime({**p, 'kv_cache_source': 'unverified'})


def test_actual_provider_usage_cannot_exceed_reserved_input_even_if_estimate_fits(tmp_path, monkeypatch):
    from iris.benchmark import providers
    session = providers.LocalSession({'prompt': 'task', 'tools': [], 'profile': profile(),
                                       'base_url': 'http://127.0.0.1:11435'}, tmp_path)
    monkeypatch.setattr(session, 'verify', lambda: None)
    monkeypatch.setattr(providers, 'http_json', lambda *a, **k: {
        'choices': [{'message': {'content': 'ok'}, 'finish_reason': 'stop'}],
        'usage': {'prompt_tokens': 20000, 'completion_tokens': 1}})
    with pytest.raises(RuntimeError, match='context window'):
        session.complete([{'role': 'user', 'content': 'task'}], [])


def test_submission_boundary_stops_before_provider_verification_or_budget(tmp_path, monkeypatch):
    from iris.benchmark import providers
    session = providers.LocalSession({'prompt': 'task', 'tools': [], 'profile': profile(),
                                      'base_url': 'http://127.0.0.1:11435'}, tmp_path)
    def unexpected():
        pytest.fail('submission must stop before contacting the Provider')
    monkeypatch.setattr(session, 'verify', unexpected)
    session.on_request = lambda: setattr(session, 'cancelled', True)
    with pytest.raises(RuntimeError, match='session closed'):
        session.complete([{'role': 'user', 'content': 'task'}], [])
    assert session.budget.calls == 0 and session.calls == []
