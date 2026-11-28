"""W18-04: Hermes TTS must produce a real, approved local audio artifact."""

from __future__ import annotations

import base64
from types import SimpleNamespace

from iris.infrastructure.absorbed_tool_aliases import resolve_action
from iris.system.control_surface import ActionRegistry, runs_off_ui_thread
from iris.ui.control_actions.provider_status import register_provider_status_actions


def _window(tmp_path):
    prefs = SimpleNamespace(
        tts_enabled=False,
        voice_runtime_url="http://127.0.0.1:18765",
        tts_use_voice_profile=True,
        tts_voice_prompt_hash="",
        tts_model="Qwen/Qwen3-TTS-12Hz-0.6B-Base",
        tts_tone_routing=False,
        tts_engine="qwen",
        tts_custom_speaker="iris",
        tts_custom_model_path="",
        gpt_sovits_url="http://127.0.0.1:9880",
        voice_data_dir=str(tmp_path),
        tts_reference_audio="",
        tts_reference_text="",
    )
    return SimpleNamespace(_voice_prefs=prefs, _voice_runtime=SimpleNamespace(set_base_url=lambda _: None, ensure_started=lambda **_: None))


def test_tts_contract_is_approved_and_off_ui(tmp_path):
    registry = ActionRegistry()
    register_provider_status_actions(_window(tmp_path), registry)
    assert resolve_action("text_to_speech", "home") == "voice.synthesize"
    assert registry.spec("voice.synthesize").confirm_required
    assert runs_off_ui_thread("voice.synthesize")
    assert registry.spec("voice.tts_status").confirm_required is False


def test_tts_stream_yields_valid_wav(tmp_path, monkeypatch):
    import iris.ui.control_actions.provider_status as provider_status

    samples = b"\x01\x00" * 100

    class FakeClient:
        def __init__(self, **_):
            pass

        def health(self, **_):
            return SimpleNamespace(mock_mode=False, status="ok")

        def iter_tts_speech_stream(self, **kwargs):
            assert kwargs["text"] == "안녕하세요"
            assert kwargs["engine"] == "qwen"
            assert 0 < kwargs["timeout_sec"] <= 300
            yield {"type": "start", "sample_rate": 24000}
            yield {"type": "chunk", "pcm_b64": base64.b64encode(samples).decode()}
            yield {"type": "end"}

    monkeypatch.setattr(provider_status, "VoiceRuntimeClient", FakeClient)
    monkeypatch.setattr(provider_status, "_audio_output_dir", lambda: tmp_path)
    registry = ActionRegistry()
    register_provider_status_actions(_window(tmp_path), registry)
    registry.set_human_confirm(lambda spec, args: True)
    result = registry.invoke("voice.synthesize", {"text": "안녕하세요"})
    assert result["ok"], result
    artifact = result["result"]
    import wave

    with wave.open(artifact["audio_path"], "rb") as wav:
        assert wav.getframerate() == 24000
        assert wav.readframes(100) == samples


def test_tts_rejects_mock_runtime(tmp_path, monkeypatch):
    import iris.ui.control_actions.provider_status as provider_status

    class MockClient:
        def __init__(self, **_):
            pass

        def health(self, **_):
            return SimpleNamespace(mock_mode=True, status="ok")

    monkeypatch.setattr(provider_status, "VoiceRuntimeClient", MockClient)
    monkeypatch.setattr(provider_status, "_audio_output_dir", lambda: tmp_path)
    registry = ActionRegistry()
    register_provider_status_actions(_window(tmp_path), registry)
    registry.set_human_confirm(lambda spec, args: True)
    result = registry.invoke("voice.synthesize", {"text": "안녕하세요"})
    assert not result["ok"]
    assert "mock" in result["error"].lower()


def test_tts_denial_never_starts_runtime(tmp_path):
    window = _window(tmp_path)
    window._voice_runtime.ensure_started = lambda **_: (_ for _ in ()).throw(AssertionError("started"))
    registry = ActionRegistry()
    register_provider_status_actions(window, registry)
    registry.set_human_confirm(lambda spec, args: False)
    result = registry.invoke("voice.synthesize", {"text": "안녕하세요"})
    assert not result["ok"]
    assert result["result"]["approval_required"]


def test_tts_stream_failure_removes_partial_wav(tmp_path, monkeypatch):
    import iris.ui.control_actions.provider_status as provider_status

    class BrokenClient:
        def __init__(self, **_):
            pass

        def health(self, **_):
            return SimpleNamespace(mock_mode=False, status="ok")

        def iter_tts_speech_stream(self, **_):
            yield {"type": "start", "sample_rate": 24000}
            yield {"type": "chunk", "pcm_b64": base64.b64encode(b"\x01\x00").decode()}
            raise RuntimeError("stream failed")

    monkeypatch.setattr(provider_status, "VoiceRuntimeClient", BrokenClient)
    monkeypatch.setattr(provider_status, "_audio_output_dir", lambda: tmp_path)
    registry = ActionRegistry()
    register_provider_status_actions(_window(tmp_path), registry)
    registry.set_human_confirm(lambda spec, args: True)
    result = registry.invoke("voice.synthesize", {"text": "안녕하세요"})
    assert not result["ok"]
    assert not list(tmp_path.glob("*.wav"))


def test_play_reports_queued_only_after_ui_enqueue(tmp_path, monkeypatch):
    import iris.ui.control_actions.provider_status as provider_status

    queued = []
    window = _window(tmp_path)
    window._tts_can_start = lambda _: True
    window._enqueue_tts = queued.append
    monkeypatch.setattr(provider_status, "_call_on_ui", lambda _window, fn: fn())
    registry = ActionRegistry()
    register_provider_status_actions(window, registry)
    registry.set_human_confirm(lambda spec, args: True)
    result = registry.invoke("voice.play", {"text": "읽어줘"})
    assert result["ok"], result
    assert result["result"]["playback_status"] == "queued"
    assert queued == ["읽어줘"]


def test_save_path_outside_home_is_rejected(tmp_path):
    registry = ActionRegistry()
    register_provider_status_actions(_window(tmp_path), registry)
    registry.set_human_confirm(lambda spec, args: True)
    result = registry.invoke("voice.synthesize", {"text": "안녕하세요", "save_path": "C:\\outside.wav"})
    assert not result["ok"]
    assert "path" in result["error"].lower()


def test_tts_cancellation_removes_partial_wav(tmp_path, monkeypatch):
    import iris.ui.control_actions.provider_status as provider_status

    class CancelledClient:
        def __init__(self, **_):
            pass

        def health(self, **_):
            return SimpleNamespace(mock_mode=False, status="ok")

        def iter_tts_speech_stream(self, **kwargs):
            yield {"type": "start", "sample_rate": 24000}
            yield {"type": "chunk", "pcm_b64": base64.b64encode(b"\x01\x00").decode()}
            kwargs["cancel_event"].set()
            yield {"type": "end"}

    monkeypatch.setattr(provider_status, "VoiceRuntimeClient", CancelledClient)
    monkeypatch.setattr(provider_status, "_audio_output_dir", lambda: tmp_path)
    registry = ActionRegistry()
    register_provider_status_actions(_window(tmp_path), registry)
    registry.set_human_confirm(lambda spec, args: True)
    result = registry.invoke("voice.synthesize", {"text": "안녕하세요"})
    assert result["status"] == "cancelled"
    assert not list(tmp_path.glob("*.wav"))


def test_save_path_refuses_existing_file_without_overwrite(tmp_path):
    target = tmp_path / "already.wav"
    target.write_bytes(b"existing")
    registry = ActionRegistry()
    register_provider_status_actions(_window(tmp_path), registry)
    registry.set_human_confirm(lambda spec, args: True)
    result = registry.invoke("voice.synthesize", {"text": "안녕하세요", "save_path": str(target)})
    assert not result["ok"]
    assert target.read_bytes() == b"existing"


def test_tts_writes_approved_save_path(tmp_path, monkeypatch):
    import iris.ui.control_actions.provider_status as provider_status

    class FakeClient:
        def __init__(self, **_):
            pass

        def health(self, **_):
            return SimpleNamespace(mock_mode=False, status="ok")

        def iter_tts_speech_stream(self, **_):
            yield {"type": "start", "sample_rate": 24000}
            yield {"type": "chunk", "pcm_b64": base64.b64encode(b"\x01\x00" * 50).decode()}
            yield {"type": "end"}

    monkeypatch.setattr(provider_status, "VoiceRuntimeClient", FakeClient)
    target = tmp_path / "approved.wav"
    registry = ActionRegistry()
    register_provider_status_actions(_window(tmp_path), registry)
    registry.set_human_confirm(lambda spec, args: True)
    result = registry.invoke("voice.synthesize", {"text": "안녕하세요", "save_path": str(target)})
    assert result["ok"], result
    assert result["result"]["audio_path"] == str(target)
    assert target.is_file()


def test_stream_socket_uses_deadline_override(monkeypatch):
    import iris.audio.voice_runtime_client as client_module

    seen = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def __iter__(self):
            return iter([b'{"type":"end"}\n'])

    def urlopen(_request, *, timeout):
        seen.append(timeout)
        return Response()

    monkeypatch.setattr(client_module.urllib.request, "urlopen", urlopen)
    client = client_module.VoiceRuntimeClient()
    assert list(client.iter_tts_speech_stream(text="hello", timeout_sec=2.0)) == [{"type": "end"}]
    assert seen == [2.0]
