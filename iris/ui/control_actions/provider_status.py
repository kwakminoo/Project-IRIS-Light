"""Image availability and the approved local Desktop Voice synthesis action."""

from __future__ import annotations

import base64
import contextvars
import threading
import time
import uuid
import wave
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from iris.audio.voice_runtime_client import VoiceRuntimeClient
from iris.audio.workers import abort_http_response
from iris.system.control_surface import ActionRegistry, err_result, ok_result
from iris.system.execution_context import host_tool_cancelled
from iris.system.execution_policy import check_path_allowed
from iris.ui.control_bindings import _call_on_ui


def _audio_output_dir() -> Path:
    return Path.home() / ".iris-light" / "audio" / "generated"


def _local_runtime_url(raw: object) -> str:
    url = str(raw or "").strip()
    parsed = urlsplit(url)
    if (
        parsed.scheme != "http"
        or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
        or parsed.username
        or parsed.password
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Desktop Voice runtime URL must be local HTTP")
    return url


def _voice_payload(prefs: Any) -> dict[str, Any]:
    use_profile = bool(getattr(prefs, "tts_use_voice_profile", True))
    tone_routing = bool(getattr(prefs, "tts_tone_routing", True))
    return {
        "voice_prompt_hash": "" if use_profile else str(getattr(prefs, "tts_voice_prompt_hash", "") or ""),
        "tts_model_name": str(getattr(prefs, "tts_model", "") or "Qwen/Qwen3-TTS-12Hz-0.6B-Base"),
        "tone": None if tone_routing else "neutral",
        "engine": str(getattr(prefs, "tts_engine", "") or "qwen"),
        "custom_speaker": str(getattr(prefs, "tts_custom_speaker", "") or "iris"),
        "custom_model_path": str(getattr(prefs, "tts_custom_model_path", "") or ""),
        "gpt_sovits_url": str(getattr(prefs, "gpt_sovits_url", "") or "http://127.0.0.1:9880"),
        "voice_data_dir": str(getattr(prefs, "voice_data_dir", "") or ""),
        "tone_routing": tone_routing,
    }


def _requested_output_path(raw: object) -> Path | None:
    if raw is None or raw == "":
        return None
    if not isinstance(raw, str):
        raise ValueError("save_path must be an absolute .wav path")
    path = Path(raw).expanduser()
    if not path.is_absolute() or path.suffix.lower() != ".wav":
        raise ValueError("save_path must be an absolute .wav path")
    decision = check_path_allowed(Path.home(), path, write=True)
    if not decision.allowed:
        raise ValueError(f"save_path: {decision.reason}")
    path = path.resolve()
    if not path.parent.is_dir():
        raise ValueError("save_path parent directory does not exist")
    if path.exists():
        raise ValueError("save_path already exists")
    return path


def _synthesize(window: Any, args: dict[str, Any]) -> dict[str, Any]:
    action = "voice.synthesize"
    raw_text = args.get("text")
    if not isinstance(raw_text, str) or not raw_text.strip() or len(raw_text) > 2000:
        return err_result(action, "text must be a nonempty string of at most 2000 characters")
    text = raw_text.strip()
    prefs = getattr(window, "_voice_prefs", None)
    manager = getattr(window, "_voice_runtime", None)
    if prefs is None or manager is None:
        return err_result(action, "Desktop Voice is unavailable")
    try:
        runtime_url = _local_runtime_url(getattr(prefs, "voice_runtime_url", ""))
        requested_path = _requested_output_path(args.get("save_path"))
    except ValueError as exc:
        return err_result(action, str(exc))
    payload = _voice_payload(prefs)
    cancelled = threading.Event()
    finished = threading.Event()
    response: list[Any | None] = [None]
    stop_reason = ["cancelled"]
    deadline = time.monotonic() + 300.0
    context = contextvars.copy_context()

    def watch_cancel() -> None:
        while not finished.wait(0.2):
            if context.run(host_tool_cancelled) or time.monotonic() >= deadline:
                if time.monotonic() >= deadline:
                    stop_reason[0] = "timeout"
                cancelled.set()
                abort_http_response(response[0])
                return

    def set_response(value: Any | None) -> None:
        response[0] = value
        if value is not None and cancelled.is_set():
            abort_http_response(value)

    watcher = threading.Thread(target=watch_cancel, daemon=True, name="iris-tts-cancel")
    watcher.start()
    output_path: Path | None = None
    created = False
    complete = False
    try:
        manager.set_base_url(runtime_url)
        started = manager.ensure_started(mock_mode=False, timeout_sec=120.0, cancel_event=cancelled)
        client = VoiceRuntimeClient(base_url=runtime_url)
        health = client.health(timeout=3.0)
        if bool(getattr(started, "mock_mode", False)) or health.mock_mode:
            return err_result(action, "mock Voice Runtime cannot produce a real WAV")
        if cancelled.is_set():
            return err_result(action, f"synthesis {stop_reason[0]}", status=stop_reason[0])
        if (
            payload["engine"] == "qwen"
            and not bool(getattr(prefs, "tts_use_voice_profile", True))
            and not payload["voice_prompt_hash"]
        ):
            payload["voice_prompt_hash"] = client.voice_prepare(
                ref_audio_path=str(getattr(prefs, "tts_reference_audio", "") or ""),
                ref_text=str(getattr(prefs, "tts_reference_text", "") or ""),
                tts_model_name=payload["tts_model_name"],
            )
        if requested_path is None:
            output_dir = _audio_output_dir()
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / f"iris-tts-{uuid.uuid4().hex}.wav"
        else:
            output_path = requested_path
        sample_rate = 0
        sample_count = 0
        has_signal = False
        ended = False
        with output_path.open("xb") as output_file:
            created = True
            with wave.open(output_file, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                stream = client.iter_tts_speech_stream(
                    text=text,
                    cancel_event=cancelled,
                    response_callback=set_response,
                    timeout_sec=max(1.0, deadline - time.monotonic()),
                    **payload,
                )
                for event in stream:
                    if cancelled.is_set():
                        break
                    kind = str(event.get("type") or "")
                    if kind == "start":
                        sample_rate = int(event.get("sample_rate") or 0)
                        if not 8000 <= sample_rate <= 192000:
                            raise ValueError("invalid TTS sample rate")
                        wav.setframerate(sample_rate)
                    elif kind == "chunk":
                        if sample_rate == 0:
                            raise ValueError("TTS stream missing audio format")
                        chunk = base64.b64decode(str(event.get("pcm_b64") or ""), validate=True)
                        if len(chunk) % 2:
                            raise ValueError("invalid TTS PCM chunk")
                        wav.writeframes(chunk)
                        sample_count += len(chunk) // 2
                        has_signal = has_signal or any(chunk)
                    elif kind == "end":
                        ended = True
                        break
        if cancelled.is_set():
            return err_result(action, f"synthesis {stop_reason[0]}", status=stop_reason[0])
        if not ended or sample_count == 0 or not has_signal:
            return err_result(action, "TTS stream did not produce real audio")
        complete = True
        return ok_result(
            action,
            {
                "audio_path": str(output_path),
                "format": "wav",
                "sample_rate": sample_rate,
                "duration_sec": round(sample_count / sample_rate, 3),
                "text": text,
            },
        )
    except Exception as exc:
        if cancelled.is_set():
            return err_result(action, f"synthesis {stop_reason[0]}", status=stop_reason[0])
        return err_result(action, str(exc) or type(exc).__name__)
    finally:
        finished.set()
        if not complete and created and output_path is not None:
            output_path.unlink(missing_ok=True)


def _play(window: Any, args: dict[str, Any]) -> dict[str, Any]:
    action = "voice.play"
    text = args.get("text")
    if not isinstance(text, str) or not text.strip() or len(text) > 2000:
        return err_result(action, "text must be a nonempty string of at most 2000 characters")
    text = text.strip()

    def queue_on_ui() -> bool:
        if not window._tts_can_start("last"):
            return False
        window._enqueue_tts(text)
        return True

    try:
        if not _call_on_ui(window, queue_on_ui):
            return err_result(action, "Desktop Voice could not queue playback")
    except Exception as exc:
        return err_result(action, str(exc) or type(exc).__name__)
    return ok_result(action, {"playback_status": "queued", "text": text})


def register_provider_status_actions(window: Any, registry: ActionRegistry) -> None:
    def image_status(_args: dict[str, Any]) -> dict[str, Any]:
        # No Native image provider Speak path yet — honest unsupported.
        return ok_result(
            "image.status",
            {
                "provider": None,
                "status": "not_installed",
                "supported": False,
                "payload": None,
                "note": (
                    "Iris has no Speak image-generation provider. "
                    "Do not invent image bytes. Use vision.analyze_attachment for "
                    "understanding attached images."
                ),
            },
        )

    def voice_tts_status(_args: dict[str, Any]) -> dict[str, Any]:
        prefs = getattr(window, "_voice_prefs", None)
        runtime_ready = bool(getattr(window, "_tts_runtime_ready", False))
        tts_enabled = bool(getattr(prefs, "tts_enabled", False)) if prefs is not None else False
        if not tts_enabled:
            status = "needs_approval"
            note = (
                "Automatic Desktop Voice playback is off. Explicit voice.synthesize "
                "or voice.play can run after user approval."
            )
        elif not runtime_ready:
            status = "needs_approval"
            note = (
                "TTS runtime is not running. Approved synthesis will attempt local "
                "startup and report installation errors."
            )
        else:
            status = "needs_approval"
            note = (
                "TTS runtime is ready. voice.synthesize and voice.play require "
                "user confirmation; this action returns status only."
            )
        return ok_result(
            "voice.tts_status",
            {
                "provider": "desktop_voice",
                "status": status,
                "supported": True,
                "runtime_ready": runtime_ready,
                "tts_enabled": tts_enabled,
                "payload": None,
                "note": note,
            },
        )

    registry.register(
        "image.status",
        image_status,
        summary=(
            "Probe image-generation provider availability. Returns not_installed "
            "when no provider is wired. Never returns image bytes. "
            "Hermes image_generate absorb (L2 status-only)."
        ),
        risk="low",
        confirm_required=False,
    )
    registry.register(
        "voice.tts_status",
        voice_tts_status,
        summary=(
            "Probe Desktop Voice TTS availability and approval requirements. "
            "Never returns audio bytes."
        ),
        risk="low",
        confirm_required=False,
    )
    registry.register(
        "voice.synthesize",
        lambda args: _synthesize(window, args),
        summary=(
            "Synthesize text with the configured local Desktop Voice and return a real WAV "
            "artifact path after user approval. Required: text. Optional: save_path "
            "(absolute .wav under user home, no overwrite). Does not play audio."
        ),
        risk="medium",
        confirm_required=True,
    )
    registry.register(
        "voice.play",
        lambda args: _play(window, args),
        summary="Queue text for playback through the configured Desktop Voice after user approval. Returns queued status, not playback completion.",
        risk="medium",
        confirm_required=True,
    )
