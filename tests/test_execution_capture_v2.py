from copy import deepcopy
from types import SimpleNamespace

from iris.engine._sidecar_main import _capture_execution_requests


def test_direct_http_request_matches_capture_with_original_secrets_untouched(monkeypatch):
    import io
    import json
    from iris.infrastructure import openai_compat_client as client

    bodies, events = [], []
    def send(request, **kwargs):
        bodies.append(json.loads(request.data))
        return io.BytesIO(b'data: [DONE]\n')
    monkeypatch.setattr(client, "urlopen", send)
    messages = [{"role": "user", "content": "api_key=SYNTHETIC-SECRET"}]
    for observer in (None, lambda kind, event: events.append(event)):
        list(client.stream_chat("http://localhost/v1", "fixture", "m", messages, request_observer=observer))
    assert bodies[0] == bodies[1]
    assert bodies[0]["messages"] == messages
    assert "SYNTHETIC-SECRET" not in str(events)
    assert events[0]["capture_stage"] == "http_request_body"


def test_actual_request_capture_is_opt_in_sanitized_and_observer_failure_isolated():
    for enabled in (False, True):
        for broken in (False, True):
            delivered, events = [], []
            def call(body, **kwargs):
                delivered.append(deepcopy(body))
                return "result"
            def emit(event):
                if broken:
                    raise OSError("synthetic recorder error")
                events.append(event)
            agent = SimpleNamespace(_interruptible_api_call=call, _interruptible_streaming_api_call=call)
            raw = {"record_execution": enabled, "turn_id": "turn", "provider": "fixture"}
            _capture_execution_requests(agent, raw, emit)
            request = {"model": "m", "messages": [{"role": "assistant", "content": "visible", "reasoning_content": "HIDDEN"}], "api_key": "HIDDEN"}
            before = deepcopy(request)
            assert agent._interruptible_api_call(request) == "result"
            assert agent._interruptible_streaming_api_call(request, on_first_delta=lambda: None) == "result"
            assert delivered == [before, before] and request == before
            assert len(events) == (2 if enabled and not broken else 0)
            assert "HIDDEN" not in str(events)
            if events:
                assert events[0]["payload"]["messages"][0]["content"] == "visible"
                assert events[0]["request_id"] != events[1]["request_id"]


def test_installed_core_sidecar_captures_actual_scripted_provider_input(tmp_path):
    from pathlib import Path
    from test_wave18_hotfix2_provider_e2e import _scripted_provider
    from iris.engine._home import checkout_python
    from iris.engine.runtime import Engine
    from iris.engine.types import CancelToken, ChatTranscript, EngineHome, InternalSidecar, StatelessTurn, TurnFinished
    from iris.infrastructure.agent_runtime import iris_agent_repo_dir
    from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
    from iris.storage.execution_privacy import sanitize

    python = checkout_python(iris_agent_repo_dir())
    assert python is not None, "installed core interpreter is required for the scripted Provider check"
    home = tmp_path / "engine"
    home.mkdir()
    (home / "config.yaml").write_text("agent:\n  tool_choice: auto\n", encoding="utf-8")
    captured = []
    with _scripted_provider(lambda request, n: {"role": "assistant", "content": "READY"}) as (server, requests):
        engine = Engine(InternalSidecar(home=EngineHome(home)), staged_python=python)
        engine.bind_execution_recorder(lambda kind, payload: captured.append((kind, payload)))
        turn = StatelessTurn(
            ChatTranscript.parse([{"role": "user", "content": "Reply READY to this synthetic check."}]),
            IrisAgentInferenceTarget("fixture", "custom", f"http://127.0.0.1:{server.server_port}/v1", "fixture-key"),
            CancelToken(), allowed_actions=frozenset(),
        )
        try:
            events = list(engine.run_turn(turn))
        finally:
            engine.shutdown()
    assert any(isinstance(e, TurnFinished) for e in events), events
    inputs = [p for kind, p in captured if kind == "model_input"]
    assert inputs and requests
    assert inputs[-1]["payload"]["messages"] == sanitize(requests[-1])[0]["messages"]
    assert inputs[-1]["capture_stage"] == "provider_transport_arguments"
    assert any(kind == "model_output" for kind, _ in captured)


def test_routine_ollama_http_capture_and_observed_usage_do_not_change_request(monkeypatch):
    import io
    import json
    from iris.infrastructure import ollama_client
    from iris.ui.workers.backend_call import BackendRoute
    from iris.ui.workers.routine_run_worker import RoutineRunWorker
    bodies, records, outcomes = [], [], []
    def send(request, **kwargs):
        bodies.append(json.loads(request.data))
        return io.BytesIO(b'{"message":{"content":"DONE"},"done":true,"prompt_eval_count":12,"eval_count":3}\n')
    monkeypatch.setattr(ollama_client, "urlopen", send)
    monkeypatch.setattr(ollama_client.OllamaClient, "model_context_length", lambda *a, **kw: 8192)
    for observer in (None, lambda kind, event: records.append((kind, event))):
        worker = RoutineRunWorker(1, BackendRoute(backend="ollama", model="fixture"), [{"role": "user", "content": "한글 😀"}], on_event=observer)
        worker.finished_ok.connect(lambda _, text: outcomes.append(text))
        worker.run()
    assert outcomes == ["DONE", "DONE"] and bodies[0] == bodies[1]
    inputs = [data for kind, data in records if kind == "model_input"]
    assert inputs[0]["payload"] == bodies[1]
    usage = [data for kind, data in records if kind == "model_usage"]
    assert usage[0]["input_tokens"] == 12 and usage[0]["output_tokens"] == 3


def test_engine_recorder_enable_failure_does_not_change_turn():
    import io
    import json
    from test_iris_engine_runtime import _turn
    from iris.engine.runtime import Engine
    engine = object.__new__(Engine)
    def recorder(*args):
        pass
    recorder.enabled = lambda: (_ for _ in ()).throw(OSError("synthetic failure"))
    engine.bind_execution_recorder(recorder)
    stream = io.StringIO()
    engine._write_turn(SimpleNamespace(stdin=stream), _turn())
    sent = json.loads(stream.getvalue())
    assert sent["record_execution"] is False
    assert sent["messages"] == [{"role": "user", "content": "hi"}]


def test_routine_openai_usage_preserves_known_counts_and_unknowns(monkeypatch):
    import io
    from iris.infrastructure import openai_compat_client as client
    from iris.ui.workers.backend_call import BackendRoute, collect_reply
    monkeypatch.setattr(client, "urlopen", lambda *a, **kw: io.BytesIO(
        b'data: {"choices":[],"usage":{"prompt_tokens":7}}\n\ndata: [DONE]\n'))
    records = []
    collect_reply(BackendRoute(backend="api", model="m", base_url="http://localhost/v1"), [],
                  request_observer=lambda kind, data: records.append((kind, data)))
    usage = [data for kind, data in records if kind == "model_usage"]
    assert usage[0]["input_tokens"] == 7
    assert usage[0]["output_tokens"] is None
