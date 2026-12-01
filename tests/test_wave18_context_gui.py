"""GUI prompt budget keeps connected-service turns tool-capable on local models."""

from types import SimpleNamespace

from iris.ui.window.main_window import MainWindow


def test_simple_local_chat_has_small_system_prompt():
    window = SimpleNamespace(
        _history=[{"role": "user", "content": "Reply exactly READY."}],
        _db=None, _pending_handoff="", _pending_past_chats="",
        _use_hermes_backend=lambda: True, _workspace_mode="assistant",
        _workspace_screen_context=lambda: "",
    )
    system = MainWindow._chat_messages_with_project_context(window)[0]["content"]
    assert len(system) < 1500
    assert "workspace_open_email" in system


def test_connected_service_request_uses_compact_agent_tool_guidance():
    window = SimpleNamespace(
        _history=[{"role": "user", "content": "Ask the connected weather service for its current reading."}],
        _db=None, _pending_handoff="", _pending_past_chats="",
        _use_hermes_backend=lambda: True,
        _workspace_mode="assistant", _workspace_screen_context=lambda: "",
    )
    system = MainWindow._chat_messages_with_project_context(window)[0]["content"]
    assert "Use the named connected service's tool" in system
    assert "routine.create" not in system


def test_memory_update_request_does_not_carry_unrelated_ui_manual():
    window = SimpleNamespace(
        _history=[{"role": "user", "content": "Use Iris memory_search, then memory_update this fact."}],
        _db=None, _pending_handoff="", _pending_past_chats="",
        _use_hermes_backend=lambda: True,
        _workspace_mode="assistant", _workspace_screen_context=lambda: "",
    )
    system = MainWindow._chat_messages_with_project_context(window)[0]["content"]
    assert "Perform each requested step" in system
    assert "routine.create" not in system


def test_attached_image_vision_request_keeps_room_for_tool_schema():
    window = SimpleNamespace(
        _history=[{"role": "user", "content": "Use Iris vision_analyze on the attached image."}],
        _db=None, _pending_handoff="", _pending_past_chats="",
        _use_hermes_backend=lambda: True,
        _workspace_mode="assistant", _workspace_screen_context=lambda: "",
    )
    system = MainWindow._chat_messages_with_project_context(window)[0]["content"]
    assert "Perform each requested step" in system
    assert "routine.create" not in system


def test_past_chat_search_request_keeps_room_for_search_result():
    window = SimpleNamespace(
        _history=[{"role": "user", "content": "Use Iris session_search to find my past conversation."}],
        _db=None, _pending_handoff="", _pending_past_chats="",
        _use_hermes_backend=lambda: True,
        _workspace_mode="assistant", _workspace_screen_context=lambda: "",
    )
    system = MainWindow._chat_messages_with_project_context(window)[0]["content"]
    assert "Perform each requested step" in system
    assert "routine.create" not in system


def test_agent_orchestration_requests_keep_room_for_tool_schema():
    for request in (
        "Use Iris todo_list to track this task.",
        "Use Iris clarify to ask a question.",
        "Use Iris delegate_task for a child task.",
    ):
        window = SimpleNamespace(
            _history=[{"role": "user", "content": request}],
            _db=None, _pending_handoff="", _pending_past_chats="",
            _use_hermes_backend=lambda: True,
            _workspace_mode="assistant", _workspace_screen_context=lambda: "",
        )
        system = MainWindow._chat_messages_with_project_context(window)[0]["content"]
        assert "Perform each requested step" in system, request
