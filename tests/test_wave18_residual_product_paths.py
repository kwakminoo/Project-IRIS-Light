"""W18-04 residual Hermes paths must reach product services honestly."""

from __future__ import annotations

import json
from types import SimpleNamespace

from iris.system.control_surface import ActionRegistry
from iris.ui.control_actions.connections import register_connections_actions


def test_connections_status_never_echoes_probe_secrets(monkeypatch):
    from iris.system import iris_agent_control_sync as sync

    monkeypatch.setattr(
        sync,
        "audit_all_mcp_servers",
        lambda: [{"name": "sample", "ok": False, "enabled": True, "kind": "stdio", "detail": "command not found: --token=private-value"}],
    )
    monkeypatch.setattr(
        sync,
        "verify_install",
        lambda: SimpleNamespace(mcp_installed=False, ok=False, mobile_mcp_installed=False, errors=["api_key=second-private-value"]),
    )
    registry = ActionRegistry()
    register_connections_actions(registry)
    result = registry.invoke("connections.status", {})
    payload = json.dumps(result, ensure_ascii=False)
    assert result["ok"]
    assert "private-value" not in payload
    assert "second-private-value" not in payload


def test_cronjob_manage_uses_real_routine_store(tmp_path):
    from iris.storage.database import Database
    from iris.ui.control_actions.routine import register_routine_actions

    db = Database(tmp_path / "routines.db")
    events = []
    window = SimpleNamespace(
        _db=db,
        _sync_iris_wiki=lambda **kwargs: events.append(kwargs),
        _run_routine_now=lambda routine: events.append(("run", routine.id)) or True,
    )
    registry = ActionRegistry()
    register_routine_actions(window, registry)
    try:
        task = "매일 9시에 뉴스를 요약해줘"
        created = registry.invoke("routine.manage", {"operation": "create", "name": "daily news", "task": task, "kind": "daily", "time_of_day": "09:00"})
        assert created["ok"], created
        routine = created["result"]["routine"]
        assert routine["task"] == task
        assert routine["next_run_at"]
        listed = registry.invoke("routine.manage", {"operation": "list"})
        assert listed["result"]["routines"][0]["id"] == routine["id"]
        updated = registry.invoke("routine.manage", {"operation": "update", "id": routine["id"], "enabled": False})
        assert updated["result"]["routine"]["enabled"] is False
        ran = registry.invoke("routine.manage", {"operation": "run", "id": routine["id"]})
        assert ran["ok"] and ("run", routine["id"]) in events
        deleted = registry.invoke("routine.manage", {"operation": "delete", "id": routine["id"]})
        assert deleted["ok"]
        assert registry.invoke("routine.manage", {"operation": "list"})["result"]["count"] == 0
    finally:
        db.close()


def test_cronjob_schema_exposes_supported_schedule_and_search_fields():
    from iris.infrastructure.speak_capability import PHASE4_ALLOWLIST

    grant = PHASE4_ALLOWLIST.grant("routine.manage")
    assert grant is not None
    props = grant.parameters["properties"]
    for field in (
        "time_of_day",
        "weekdays",
        "interval_minutes",
        "at",
        "deliver",
        "model",
        "wake_when_closed",
        "search",
        "search_engine",
    ):
        assert field in props
    assert "schedule" not in props  # The dispatcher does not parse a free-form schedule.


def test_computer_use_names_real_tools_and_rejects_generic_desktop():
    from iris.infrastructure.speak_capability import engine_tool_schemas
    from iris.ui.control_actions.computer import register_computer_actions

    registry = ActionRegistry()
    register_computer_actions(registry)
    result = registry.invoke("computer.surfaces", {})
    assert result["ok"]
    assert result["result"]["observe_only"] is True
    assert "raw_desktop" in result["result"]["unsupported"]
    names = {row["name"] for row in engine_tool_schemas("home")}
    for surface in result["result"]["supported"]:
        assert set(surface["speak_tools"]) <= names


def test_image_generate_reports_unsupported_without_fake_image():
    from iris.infrastructure.absorbed_tool_aliases import resolve_action
    from iris.ui.control_actions.provider_status import register_provider_status_actions

    registry = ActionRegistry()
    register_provider_status_actions(SimpleNamespace(_voice_prefs=None), registry)
    action = resolve_action("image_generate", "home")
    assert action == "image.status"
    result = registry.invoke(action, {"prompt": "draw a cat"})
    assert result["ok"]
    assert result["result"]["supported"] is False
    assert result["result"]["payload"] is None
    assert "image" not in result["result"]


def test_vision_attachment_reports_unavailable_without_local_model(tmp_path, monkeypatch):
    from iris.ui import control_bindings
    from iris.ui.control_actions.wiki import register_wiki_actions

    source = tmp_path / "image.png"
    source.write_bytes(b"placeholder")
    context = SimpleNamespace(
        surface="home",
        conversation_id="conv",
        effective_session_id=lambda: "conv",
        principal="iris.desktop",
        workspace_id="workspace",
        workspace_root=str(tmp_path),
    )
    monkeypatch.setattr(control_bindings, "trusted_execution_context", lambda _window: context)
    monkeypatch.setattr(control_bindings, "capture_execution_context", lambda _window: context)
    window = SimpleNamespace(
        _chat=SimpleNamespace(current_model=lambda: ""),
        _settings=SimpleNamespace(ollama_model="", ollama_base_url=""),
        _chat_session=SimpleNamespace(
            conversation_id="conv",
            attachments=SimpleNamespace(resolve_file=lambda *_args, **_kwargs: source),
        ),
    )
    registry = ActionRegistry()
    register_wiki_actions(window, registry)
    result = registry.invoke("vision.analyze_attachment", {"attachment_id": "image-1"})
    assert not result["ok"]
    assert result["result"]["error_code"] == "VISION_UNAVAILABLE"


def test_vision_rejects_attachment_from_other_conversation(tmp_path, monkeypatch):
    from iris.ui import control_bindings
    from iris.ui.control_actions.wiki import register_wiki_actions

    context = SimpleNamespace(
        surface="home",
        conversation_id="other-conversation",
        effective_session_id=lambda: "other-conversation",
        principal="iris.desktop",
        workspace_id="workspace",
        workspace_root=str(tmp_path),
    )
    monkeypatch.setattr(control_bindings, "trusted_execution_context", lambda _window: context)
    monkeypatch.setattr(control_bindings, "capture_execution_context", lambda _window: context)
    window = SimpleNamespace(
        _chat=SimpleNamespace(current_model=lambda: "local-vision"),
        _settings=SimpleNamespace(ollama_model="local-vision", ollama_base_url=""),
        _chat_session=SimpleNamespace(conversation_id="active-conversation", attachments=SimpleNamespace()),
    )
    registry = ActionRegistry()
    register_wiki_actions(window, registry)
    result = registry.invoke("vision.analyze_attachment", {"attachment_id": "image-1"})
    assert not result["ok"]
    assert "outside the active scope" in result["error"]


def test_vision_attachment_uses_authorized_image_and_local_reader(tmp_path, monkeypatch):
    from PIL import Image
    from iris.knowledge import page_vision
    from iris.ui import control_bindings
    from iris.ui.control_actions.wiki import register_wiki_actions

    source = tmp_path / "image.png"
    Image.new("RGB", (2, 2), "red").save(source)
    context = SimpleNamespace(
        surface="home",
        conversation_id="conv",
        effective_session_id=lambda: "conv",
        principal="iris.desktop",
        workspace_id="workspace",
        workspace_root=str(tmp_path),
    )
    monkeypatch.setattr(control_bindings, "trusted_execution_context", lambda _window: context)
    monkeypatch.setattr(control_bindings, "capture_execution_context", lambda _window: context)
    monkeypatch.setattr(page_vision, "is_local_document_vision", lambda _spec: True)
    seen = []

    def read_images(pngs, **kwargs):
        seen.append((pngs, kwargs))
        return "red square seen"

    monkeypatch.setattr(page_vision, "transcribe_images", read_images)
    window = SimpleNamespace(
        _chat=SimpleNamespace(current_model=lambda: "local-vision"),
        _settings=SimpleNamespace(ollama_model="local-vision", ollama_base_url="http://127.0.0.1:11434/v1"),
        _chat_session=SimpleNamespace(
            conversation_id="conv",
            attachments=SimpleNamespace(resolve_file=lambda *_args, **_kwargs: source),
        ),
    )
    registry = ActionRegistry()
    register_wiki_actions(window, registry)
    result = registry.invoke("vision.analyze_attachment", {"attachment_id": "image-1", "question": "what is shown?"})
    assert result["ok"], result
    assert seen and seen[0][1]["prompt"] == "what is shown?"
    assert seen[0][0][0].startswith(b"\x89PNG")
    assert "red square seen" in result["result"]["text"]
