"""ToolForcePolicy 자검 — required 플래그·respond unwrap·사이드이펙트 정직.

  .venv\\Scripts\\python.exe -m iris.runtime._check_tool_force
"""

from __future__ import annotations

from types import SimpleNamespace

from iris.runtime.tool_force import (
    EXIT_TOOL_NAMES,
    unwrap_respond_payload,
)
from iris.system.iris_agent_tool_choice import iris_tool_force_policy


def main() -> None:
    policy = iris_tool_force_policy()
    assert policy["first_llm_step"] == "required", policy
    assert policy["exit_tool"] == "respond", policy
    assert "respond" in EXIT_TOOL_NAMES

    # Vendor overlay module (Hermes PR #145164 shape)
    import importlib.util
    from pathlib import Path

    overlay = (
        Path(__file__).resolve().parents[2]
        / "vendor"
        / "iris-agent-runtime"
        / "overlays"
        / "tool_choice"
        / "tool_choice.py"
    )
    spec = importlib.util.spec_from_file_location("iris_overlay_tool_choice", overlay)
    assert spec and spec.loader
    tc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tc)
    assert tc.RESPOND_TOOL_NAME == "respond"
    agent = SimpleNamespace(
        _tool_choice="required",
        api_mode="chat_completions",
        platform="cli",
        base_url="http://127.0.0.1:11434/v1",
        provider="custom",
        _tool_choice_disabled=False,
    )
    tools = [{"type": "function", "function": {"name": "project_run", "parameters": {}}}]
    out_tools, overrides = tc.apply_tool_choice(agent, tools, {})
    assert overrides.get("tool_choice") == "required", overrides
    names = [(t.get("function") or {}).get("name") for t in out_tools]
    assert "respond" in names, names
    assert "project_run" in names

    # auto / no tools / override wins
    agent_auto = SimpleNamespace(
        _tool_choice="auto",
        api_mode="chat_completions",
        platform="cli",
        _tool_choice_disabled=False,
    )
    t2, o2 = tc.apply_tool_choice(agent_auto, tools, {})
    assert "tool_choice" not in o2
    assert t2 is tools
    t3, o3 = tc.apply_tool_choice(agent, tools, {"tool_choice": "auto"})
    assert o3["tool_choice"] == "auto"

    # respond unwrap → plain text
    msg = SimpleNamespace(
        tool_calls=[
            SimpleNamespace(name="respond", arguments='{"message":"열린 프로젝트는 demo 입니다"}')
        ],
        content="",
        finish_reason="tool_calls",
    )
    assert tc.unwrap_respond_call(msg) is True
    assert msg.content == "열린 프로젝트는 demo 입니다"
    assert msg.tool_calls is None
    assert msg.finish_reason == "stop"

    iris_u = unwrap_respond_payload("respond", '{"message":"hi"}')
    assert iris_u.was_respond and iris_u.plain_text == "hi"

    from iris.runtime.tool_force import tool_activity
    assert not tool_activity("project.run ok").count_ok
    print("tool wire contract ok")


if __name__ == "__main__":
    main()
