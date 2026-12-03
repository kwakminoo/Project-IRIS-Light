"""Technical exit-tool decoding and presentation-only progress labels."""

from __future__ import annotations

import json
from dataclasses import dataclass


EXIT_TOOL_NAMES = frozenset({"respond", "chat_only"})
RESPOND_OK_ACTIVITY = "respond ok"

@dataclass(frozen=True)
class RespondUnwrap:
    plain_text: str
    was_respond: bool


@dataclass(frozen=True)
class ToolActivity:
    name: str
    record: str
    exit_tool: bool
    count_ok: bool


def tool_activity(message: str) -> ToolActivity | None:
    """Normalize a sidecar tool label without treating tool use as success."""
    text = (message or "").strip()
    if not text:
        return None
    prefix = "[IRIS tool use:"
    if text.startswith(prefix) and text.endswith("]"):
        name = text[len(prefix) : -1].strip().lower()
    else:
        name = text.split(maxsplit=1)[0].strip().lower()
    if not name:
        return None
    exit_tool = is_exit_tool_name(name)
    record = RESPOND_OK_ACTIVITY if exit_tool else text
    return ToolActivity(name, record, exit_tool, False)


def is_exit_tool_name(name: str) -> bool:
    return str(name or "").strip().lower() in EXIT_TOOL_NAMES


def unwrap_respond_payload(name: str, arguments: str | dict | None) -> RespondUnwrap:
    """Iris recognition of respond/chat_only → plain assistant text."""
    if not is_exit_tool_name(name):
        return RespondUnwrap("", False)
    if isinstance(arguments, dict):
        message = arguments.get("message")
        if message is None and name.lower() == "chat_only":
            message = arguments.get("text") or arguments.get("content")
        text = message if isinstance(message, str) else (json.dumps(message) if message is not None else "")
        return RespondUnwrap(text, True)
    raw = arguments if isinstance(arguments, str) else ""
    try:
        parsed = json.loads(raw or "{}")
    except (TypeError, ValueError):
        return RespondUnwrap(str(raw or ""), True)
    if isinstance(parsed, dict):
        message = parsed.get("message")
        if message is None and name.lower() == "chat_only":
            message = parsed.get("text") or parsed.get("content")
        text = message if isinstance(message, str) else (json.dumps(message) if message is not None else "")
        return RespondUnwrap(text, True)
    return RespondUnwrap(str(parsed), True)
