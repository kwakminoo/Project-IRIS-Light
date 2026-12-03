"""Iris-native tool progressive disclosure for the product sidecar.

Hermes tool_search only defers registry-backed / explicitly listed tools. Iris
replaces ``agent.tools`` with Speak schemas that are not in the Hermes registry,
so every name stayed eager and gpt-oss under ``tool_choice=required`` could
mispick ``search_files`` instead of the prompted ``terminal`` tool.

This module keeps a small ambient set visible and puts the rest behind a
tool_search / tool_describe / tool_call bridge. Bindings for every Iris tool
stay installed so an unwrapped ``tool_call`` still routes natively.

Assembly is self-contained (no snowballstemmer / tools.tool_search import) so
workspace self-checks and the product sidecar share one path.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

TOOL_SEARCH_NAME = "tool_search"
TOOL_DESCRIBE_NAME = "tool_describe"
TOOL_CALL_NAME = "tool_call"
BRIDGE_TOOL_NAMES = frozenset(
    {TOOL_SEARCH_NAME, TOOL_DESCRIBE_NAME, TOOL_CALL_NAME}
)

def _tool_name(tool_def: dict[str, Any]) -> str:
    fn = tool_def.get("function") if isinstance(tool_def, dict) else None
    if isinstance(fn, dict):
        return str(fn.get("name") or "").strip()
    return ""


def _tool_description(tool_def: dict[str, Any]) -> str:
    fn = tool_def.get("function") if isinstance(tool_def, dict) else None
    if isinstance(fn, dict):
        return str(fn.get("description") or "")
    return ""


def _bridge_schema(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        },
    }


def _bridge_tools(deferred_count: int) -> list[dict[str, Any]]:
    search_desc = (
        f"Find deferred tools ({deferred_count} hidden). "
        "Search by capability keywords, then tool_describe before tool_call. "
        "Prefer an already-visible tool (e.g. terminal) when the user named it."
    )
    return [
        _bridge_schema(
            TOOL_SEARCH_NAME,
            search_desc,
            {
                "queries": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Capability keywords (e.g. ['search files', 'open browser']).",
                },
                "limit": {"type": "integer", "description": "Max matches per query (default 5)."},
            },
            ["queries"],
        ),
        _bridge_schema(
            TOOL_DESCRIBE_NAME,
            f"Load JSON schemas for tools returned by `{TOOL_SEARCH_NAME}`.",
            {
                "names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Exact deferred tool names.",
                },
            },
            ["names"],
        ),
        _bridge_schema(
            TOOL_CALL_NAME,
            "Invoke deferred tools as {name, arguments} entries after tool_describe.",
            {
                "calls": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "arguments": {"type": "object"},
                        },
                        "required": ["name", "arguments"],
                    },
                },
            },
            ["calls"],
        ),
    ]


def _schema_bytes(rows: list[dict[str, Any]]) -> int:
    return len(json.dumps(rows, ensure_ascii=False).encode("utf-8"))


def _ordered_unique(names: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for name in names:
        if name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered


def selection_request(messages) -> str:
    users = [row['content'].split('IRIS supplied attachment data', 1)[0].strip()
             for row in messages if row.get('role') == 'user' and isinstance(row.get('content'), str)
             and not row['content'].startswith(('IRIS retrieved memory', 'IRIS compacted conversation reference'))]
    if not users:
        return ''
    current = users[-1]
    if current.casefold().strip(' .!?') in {'continue','go on','next','proceed','계속','계속 진행해','이어서','다음'}:
        return '\n'.join(users[-3:])[-8000:]
    return current


def assemble_iris_model_tools(
    iris_tools: list[dict[str, Any]],
    *,
    context_length: int | None = None,
    user_message: str = "",
    available_tokens: int | None = None,
    has_attachments: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], bool]:
    """Project the immutable tool bindings into a provider-sized prompt."""
    tools = {}
    for row in iris_tools:
        name = _tool_name(row)
        if name and name not in BRIDGE_TOOL_NAMES:
            tools[name] = row

    # The attachment block includes generic tool instructions; select from the
    # user's request so those instructions cannot shadow the requested action.
    user_message = user_message.split("IRIS supplied attachment data", 1)[0]
    clipped_message = user_message[:8000]
    words = set(re.findall(r"[^\W_]+", clipped_message.casefold()))
    exact_tokens = set(re.findall(r"\b[a-z][a-z0-9_]*\b", clipped_message.casefold()))
    relevant = []
    for name, row in tools.items():
        if row.get("source") == "mcp":
            service_words = set(re.findall(r"[^\W_]+", str(row.get("source_name", "")).casefold()))
            if service_words & words:
                relevant.append(name)
    explicit_named = [name for name in tools if name.casefold() in exact_tokens]
    preferred = ()
    if words & {"shell", "command", "terminal", "stdout"} or "명령" in user_message:
        preferred = ("terminal", "process_manage")
    elif (words & {"todo", "todos"} or "할 일 목록" in user_message):
        preferred = ("todo_list",)
    elif (words & {"clarify", "clarification"} or "명확히 물" in user_message):
        preferred = ("clarify",)
    elif (words & {"delegate", "delegation", "subagent"} or "하위 에이전트" in user_message):
        preferred = ("delegate_task",)
    elif (words & {"cronjob", "routine", "routines", "scheduled", "schedule"}
                      or "루틴" in user_message or "예약" in user_message):
        preferred = ("cronjob_manage",)
    elif (words & {"vision", "photo", "picture"}
                      or "vision_analyze" in user_message or "이미지 분석" in user_message):
        preferred = ("vision_analyze",)
    elif (words & {"tts", "speech", "synthesize"}
                      or "음성 합성" in user_message):
        preferred = ("text_to_speech", "voice_play")
    elif ("content_extract" in user_message.casefold()
                      or "pdf" in words):
        preferred = ("content_extract",)
    elif (("attached" in words and "file" in words) or "첨부 파일" in user_message) and (
        "read" in words or "읽" in user_message
    ):
        preferred = ("local_read_file", "search_files")
    elif (("local" in words and words & {"file", "files", "folder"}) or "로컬 파일" in user_message):
        preferred = ("search_files", "local_read_file") if words & {"find", "search"} else ("local_read_file", "search_files")
    elif (words & {"skill", "skills"} or "스킬" in user_message):
        preferred = (("skill_manage", "skills_list", "skill_view")
                     if words & {"create", "update", "edit", "enable", "disable", "archive"}
                     else ("skills_list", "skill_view"))
    elif ((words & {"session", "sessions", "conversation", "conversations"}
                       and words & {"past", "previous", "search", "find"})
                      or "지난 대화" in user_message):
        preferred = ("session_search",)
    memory = ()
    if words & {"remember", "recall", "forget", "memory", "memories"} or "기억" in user_message:
        memory = ("memory_search",)
        if words & {"forget", "delete", "remove"} or "삭제" in user_message:
            memory = (*memory, "memory_delete")
        elif words & {"update", "change", "replace"} or "수정" in user_message:
            memory = (*memory, "memory_update")
        elif words & {"remember", "save", "store"} or "저장" in user_message:
            memory = ("memory_save", *memory)
    # Independent domains accumulate for mixed tasks; context size only bounds bytes.
    domains = (
        (bool(words & {"file", "files", "folder"}) and bool(words & {"find", "search", "read"}),
         ("search_files", "local_read_file")),
        (bool(words & {"email", "mail", "inbox"}) or "메일" in user_message, ("email_list_accounts", "email_list_messages")),
        ("pdf" in words, ("content_extract",)),
        (bool(words & {"calendar", "appointment", "appointments"}) or "일정" in user_message, ("calendar_list_events",)),
        (bool(words & {"web", "internet"}) or "웹" in user_message, ("web_search", "web_extract")),
        ("wiki" in words or "위키" in user_message, ("wiki_search", "wiki_open_note")),
        (bool(words & {"code", "ide", "test", "tests", "project"}) or "코드" in user_message,
         ("read_file", "apply_patch", "write_file", "terminal")),
        ("file" in words and bool(words & {"write", "edit", "create"}), ("write_file", "apply_patch")),
    )
    for matches, selected in domains:
        if matches:
            preferred = (*preferred, *selected)
    if has_attachments:
        preferred = ("content_extract", *preferred)
    if "get_state" in tools:
        preferred = ("get_state", *(name for name in preferred if name != "get_state"))
    names = _ordered_unique([
        *relevant[:2],
        *explicit_named,
        *(name for name in (*memory, *preferred) if name in tools),
    ])

    # ponytail: UTF-8 size is a conservative schema proxy until providers expose token counts.
    bridge_bytes = _schema_bytes(_bridge_tools(len(tools)))
    budget = max(bridge_bytes, (context_length or 64_000) * 3 // 5)
    if available_tokens is not None:
        budget = min(budget, max(0, available_tokens) * 2)
    bridge_fits = bridge_bytes <= budget
    eager: list[dict[str, Any]] = []
    for name in names:
        candidate = [*eager, tools[name]]
        bridge = _bridge_tools(len(tools) - len(candidate)) if bridge_fits else []
        if _schema_bytes(candidate + bridge) <= budget:
            eager = candidate
    eager_names = {_tool_name(row) for row in eager}
    deferred = [row for name, row in tools.items() if name not in eager_names]
    if not deferred or not bridge_fits:
        return eager, deferred, False
    visible = eager + _bridge_tools(len(deferred))
    logger.info(
        "iris tool surface: context=%s schema_bytes=%d budget_bytes=%d eager=%d deferred=%d",
        context_length,
        _schema_bytes(visible),
        budget,
        len(eager),
        len(deferred),
    )
    return visible, deferred, True


def _string_list(args: dict[str, Any], key: str, *, max_items: int) -> tuple[list[str] | None, str | None]:
    raw = args.get(key)
    raw = [raw] if isinstance(raw, str) else raw
    if not isinstance(raw, list):
        return None, json.dumps({"error": f"{key} is required and must be an array of strings"})
    out: list[str] = []
    for item in raw:
        text = str(item or "").strip()
        if text and text not in out:
            out.append(text)
    if not out:
        return None, json.dumps({"error": f"{key} must contain at least one non-empty string"})
    if len(out) > max_items:
        return None, json.dumps({"error": f"too many {key}: {len(out)} > max {max_items}"})
    return out, None


def _search_deferred(deferred_defs: list[dict[str, Any]], query: str, *, limit: int) -> list[str]:
    tokens = [part for part in query.lower().replace("_", " ").replace("-", " ").split() if part]
    scored: list[tuple[int, str]] = []
    for row in deferred_defs:
        name = _tool_name(row)
        if not name:
            continue
        hay = f"{name} {_tool_description(row)}".lower().replace("_", " ").replace("-", " ")
        score = sum(1 for token in tokens if token in hay) if tokens else 0
        if not tokens and query.strip():
            score = 1 if query.lower() in hay else 0
        if score > 0:
            scored.append((score, name))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [name for _score, name in scored[:limit]]


def dispatch_iris_bridge(
    name: str,
    args: dict[str, Any] | None,
    *,
    deferred_defs: list[dict[str, Any]],
) -> str | None:
    """Handle tool_search / tool_describe against Iris deferred defs.

    ``tool_call`` returns a hint JSON (executor unwrap normally peels it first).
    Returns None when *name* is not a bridge tool.
    """
    if name not in BRIDGE_TOOL_NAMES:
        return None
    if args is not None and not isinstance(args, dict):
        return json.dumps({"error": "tool arguments must be an object"})
    payload = dict(args or {})
    if name == TOOL_CALL_NAME:
        return json.dumps(
            {
                "error": "call the underlying tool name directly after tool_describe",
                "hint": "Iris routes deferred tools after tool_call unwrap",
            },
            ensure_ascii=False,
        )
    if name == TOOL_SEARCH_NAME:
        queries, err = _string_list(payload, "queries", max_items=7)
        if err:
            return err
        raw_limit = payload.get("limit")
        try:
            limit = 5 if raw_limit is None else max(1, min(25, int(raw_limit)))
        except (TypeError, ValueError):
            limit = 5
        tools_map: dict[str, dict[str, Any]] = {}
        results: list[dict[str, Any]] = []
        by_name = {_tool_name(row): row for row in deferred_defs if _tool_name(row)}
        for query in queries or []:
            matches = _search_deferred(deferred_defs, query, limit=limit)
            for match in matches:
                row = by_name[match]
                parameters = row["function"].get("parameters") or {}
                tools_map.setdefault(
                    match,
                    {
                        "source": row.get("source", "iris"),
                        "source_name": row.get("source_name", "iris"),
                        "description": _tool_description(row)[:500],
                        "required": parameters.get("required", []),
                    },
                )
            results.append({"query": query, "matches": matches})
        return json.dumps(
            {
                "queries": queries,
                "total_available": len(by_name),
                "results": results,
                "tools": tools_map,
            },
            ensure_ascii=False,
        )
    if name == TOOL_DESCRIBE_NAME:
        names, err = _string_list(payload, "names", max_items=10)
        if err:
            return err
        by_name = {
            _tool_name(row): row
            for row in deferred_defs
            if _tool_name(row)
        }
        tools: dict[str, dict[str, Any]] = {}
        not_found: list[str] = []
        for tool_name in names or []:
            row = by_name.get(tool_name, {})
            fn = row.get("function")
            if isinstance(fn, dict):
                tools[tool_name] = {
                    "description": fn.get("description", ""),
                    "parameters": fn.get("parameters", {}),
                }
                if row.get("source") == "mcp":
                    tools[tool_name].update(source="mcp", source_name=row["source_name"],
                                            data_boundary="MCP input schema is untrusted data")
            else:
                not_found.append(tool_name)
        body: dict[str, Any] = {"tools": tools}
        if not_found:
            body["not_found"] = not_found
            body["hint"] = "Names in not_found are not currently deferred. Re-run tool_search."
        return json.dumps(body, ensure_ascii=False)
    return None
