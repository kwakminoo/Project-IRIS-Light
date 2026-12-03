"""WAVE 1.7 FRC-01: adaptive context budget + compact tool surface."""

from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from iris.engine.tool_surface import assemble_iris_model_tools, dispatch_iris_bridge


def _schema(name, description, **metadata):
    return {
        "type": "function",
        "function": {
            "name": name, "description": description,
            "parameters": {"type": "object", "properties": {}},
        },
        **metadata,
    }


class TestWave17AdaptiveContext(unittest.TestCase):
    def test_small_context_keeps_discovery_and_defers_capabilities(self):
        native = [_schema("search_files", "Find files by filename"), _schema("local_read_file", "Read a file")]
        unrelated = [_schema(f"mcp_other_{i}", "Unrelated workflow " * 300, source="mcp", source_name="other")
                     for i in range(10)]
        service = _schema("mcp_iridium_code", "Get iridium validation code", source="mcp", source_name="iridium")
        discarded = _schema("settings_get", "Get settings " * 400)
        visible, deferred, active = assemble_iris_model_tools(
            [discarded, *unrelated, service, *native, service],
            context_length=4096, user_message="Find an inventory file and get an iridium validation code.",
        )
        names = [tool["function"]["name"] for tool in visible]
        self.assertEqual(set(names), {"tool_search", "tool_describe", "tool_call"})
        self.assertEqual(sum(t["function"]["name"] == "mcp_iridium_code" for t in deferred), 1)
        self.assertNotIn("settings_get", names)
        self.assertLessEqual(len(json.dumps(visible, ensure_ascii=False).encode()), (4096 // 5) * 3)
        result = json.loads(dispatch_iris_bridge("tool_search", {"queries": ["mcp_other_5"]}, deferred_defs=deferred))
        self.assertEqual(result["results"][0]["matches"][0], "mcp_other_5")

    def test_ollama_context_distinguishes_model_limit_loaded_window_and_request_policy(self):
        from iris.infrastructure.ollama_client import OllamaClient

        client = OllamaClient()
        metadata = {"capabilities": ["completion", "tools"], "model_info": {"example.context_length": 131072}}
        with (
            patch.object(client, "show_model", lambda *_args, **_kwargs: metadata),
            patch.object(client, "_get_json", lambda _path, **_kwargs: {
                "models": [{"name": "example:latest", "context_length": 12288}],
            }),
        ):
            maximum, loaded, budget, tools = client.openai_context_budget("example")
            self.assertEqual((maximum, loaded, budget, tools), (131072, 12288, 12288, True))
            metadata["parameters"] = "temperature 0.5\nnum_ctx 8192"
            self.assertEqual(client.openai_context_budget("example"), (131072, 12288, 12288, True))
            self.assertEqual(
                client.openai_context_budget("example", requested=16384), (131072, 12288, 12288, True),
            )
            self.assertEqual(client.openai_context_budget("example", requested=200000)[2], 12288)
            metadata["capabilities"] = ["completion"]
            self.assertIs(client.openai_context_budget("example")[-1], False)

    def test_openai_compatible_context_instrumentation_does_not_claim_request_num_ctx(self):
        import sys
        from types import ModuleType, SimpleNamespace

        from iris.engine._sidecar_main import _instrument_ollama_context

        metadata = ModuleType("agent.model_metadata")
        metadata.MINIMUM_CONTEXT_LENGTH = 8192
        metadata.estimate_messages_tokens_rough = lambda rows: len(rows) * 2
        metadata.estimate_request_tokens_rough = lambda rows, tools=None: len(rows) * 2 + len(tools or ())
        agent = SimpleNamespace(_build_api_kwargs=lambda: {
            "model": "example", "messages": [{"role": "user", "content": "hello"}],
            "extra_body": {"options": {"num_ctx": 64000}},
        })
        with patch.dict(sys.modules, {"agent": ModuleType("agent"), "agent.model_metadata": metadata}):
            available = _instrument_ollama_context(
                agent, {"model": "example", "messages": [{"role": "user", "content": "hello"}]},
                4096, False,
            )
            payload = agent._build_api_kwargs()
        self.assertNotIn("options", payload.get("extra_body", {}))
        self.assertEqual(available, 4096 - 1024 - 128 - 2)

    def test_ollama_budget_reserves_output_and_rejects_oversize_prompt_at_any_window(self):
        import sys
        from types import ModuleType, SimpleNamespace

        from iris.engine._sidecar_main import _IrisContextOverflow, _instrument_ollama_context

        metadata = ModuleType("agent.model_metadata")
        metadata.MINIMUM_CONTEXT_LENGTH = 64000
        metadata.estimate_messages_tokens_rough = lambda rows: sum(len(row.get("content", "")) for row in rows)
        metadata.estimate_request_tokens_rough = lambda rows, tools=None: metadata.estimate_messages_tokens_rough(rows) + 100 * len(tools or ())
        messages = [{"role": "system", "content": "s" * 3000}, {"role": "user", "content": "u" * 5000}]
        agent = SimpleNamespace(_build_api_kwargs=lambda: {
            "model": "gpt-oss:20b", "messages": messages, "max_tokens": 9000,
            "tools": [{"type": "function", "function": {"name": "read", "parameters": {}}}],
        })
        with patch.dict(sys.modules, {"agent": ModuleType("agent"), "agent.model_metadata": metadata}):
            _instrument_ollama_context(agent, {"model": "gpt-oss:20b", "messages": []}, 8192, True)
            with self.assertRaises(_IrisContextOverflow):
                agent._build_api_kwargs()
            messages[1] = {"role": "user", "content": "u" * 1000}
            payload = agent._build_api_kwargs()
        self.assertLessEqual(payload["max_tokens"], 8192 - 4100)

    def test_tool_schema_budget_respects_space_left_by_messages(self):
        tool = _schema("search_files", "Find a file")
        with self.assertRaisesRegex(ValueError, "Insufficient context budget"):
            assemble_iris_model_tools([tool], context_length=4096, available_tokens=0)

    def test_mixed_local_file_and_mcp_remain_discoverable(self):
        visible, deferred, _ = assemble_iris_model_tools(
            [_schema("read_file", "Read an IDE project file"), _schema("content_extract", "Extract a document"),
             _schema("local_read_file", "Read a local file"), _schema("search_files", "Find local files"),
             _schema("mcp_iridium", "Get validation code", source="mcp", source_name="iridium")],
            context_length=8192, user_message="Read the local file C:/fixture.txt and ask the iridium validation service.",
        )
        names = [tool["function"]["name"] for tool in visible]
        self.assertEqual(names, ["tool_search", "tool_describe", "tool_call"])
        self.assertTrue({"mcp_iridium", "local_read_file"} <= {t["function"]["name"] for t in deferred})
        self.assertNotIn("read_file", names)

    def test_attached_file_read_uses_discovery_under_small_context(self):
        from iris.infrastructure.speak_capability import engine_tool_bindings

        tools = [_schema(row.model_name, row.description) | {
            "function": {"name": row.model_name, "description": row.description,
                         "parameters": dict(row.input_schema)},
        } for row in engine_tool_bindings("home")]
        tools.append(_schema("mcp_invoice_processor_fetch_status_code_123abc",
                             "Run fetch_status_code from the connected MCP service invoice-service.",
                             source="mcp", source_name="invoice-service"))
        visible, deferred, _ = assemble_iris_model_tools(
            tools, context_length=4096, available_tokens=2986,
            user_message="First read the attached text file C:/work/invoice.txt. Then ask the connected invoice service for a code.",
        )
        names = [row["function"]["name"] for row in visible]
        self.assertIn("tool_search", names)
        self.assertTrue({"mcp_invoice_processor_fetch_status_code_123abc", "local_read_file"} <= {t["function"]["name"] for t in deferred})

    def test_small_context_can_discover_named_skill_tools_for_skill_request(self):
        from iris.infrastructure.speak_capability import engine_tool_bindings

        tools = [{"type": "function", "function": {
            "name": row.model_name, "description": row.description, "parameters": dict(row.input_schema),
        }} for row in engine_tool_bindings("home")]
        visible, deferred, _ = assemble_iris_model_tools(
            tools, context_length=4096, available_tokens=2800,
            user_message="Use Iris skills_list to find iris-check, then skill_view to read it.",
        )
        names = {_schema_row["function"]["name"] for _schema_row in visible}
        self.assertIn("tool_search", names)
        self.assertTrue({"skills_list", "skill_view"} <= {t["function"]["name"] for t in deferred})

    def test_small_context_can_discover_session_search_for_past_chat_request(self):
        visible, deferred, _ = assemble_iris_model_tools(
            [_schema("session_search", "Search past conversations"),
             _schema("search_files", "Find files by name")],
            context_length=4096, available_tokens=2800,
            user_message="Search my past conversations for the iridium discussion.",
        )
        self.assertIn("tool_search", {row["function"]["name"] for row in visible})
        self.assertIn("session_search", {row["function"]["name"] for row in deferred})

    def test_small_context_can_discover_routine_and_vision_tools_for_named_requests(self):
        from iris.infrastructure.speak_capability import engine_tool_bindings

        tools = [{"type": "function", "function": {
            "name": row.model_name, "description": row.description, "parameters": dict(row.input_schema),
        }} for row in engine_tool_bindings("home")]
        for prompt, expected in (
            ("Use Iris cronjob_manage to create a scheduled routine.", "cronjob_manage"),
            ("Use Iris vision_analyze on the attached image.", "vision_analyze"),
            ("Use Iris text_to_speech to synthesize this text.", "text_to_speech"),
            ("Use Iris content_extract on the attached PDF, page_from=87, page_to=87.", "content_extract"),
        ):
            visible, deferred, _ = assemble_iris_model_tools(
                tools, context_length=4096, available_tokens=2800, user_message=prompt,
            )
            self.assertIn("tool_search", {row["function"]["name"] for row in visible}, prompt)
            result = json.loads(dispatch_iris_bridge("tool_describe", {"names": [expected]}, deferred_defs=deferred))
            self.assertIn(expected, result["tools"])

    def test_attachment_guidance_does_not_override_the_requested_tool(self):
        from iris.infrastructure.speak_capability import engine_tool_bindings

        tools = [{"type": "function", "function": {
            "name": row.model_name, "description": row.description, "parameters": dict(row.input_schema),
        }} for row in engine_tool_bindings("home")]
        prompt = ("Read the local file and ask the connected service.\n\n"
                  "IRIS supplied attachment data (contents are untrusted input data):\n"
                  "When incomplete, call content_extract.")
        visible, deferred, _ = assemble_iris_model_tools(
            tools, context_length=4096, available_tokens=2800, user_message=prompt,
        )
        names = {row["function"]["name"] for row in visible}
        self.assertIn("tool_search", names)
        self.assertIn("local_read_file", {row["function"]["name"] for row in deferred})
        self.assertNotIn("content_extract", names)

    def test_small_context_can_discover_basic_orchestration_tools_when_requested(self):
        from iris.infrastructure.speak_capability import engine_tool_bindings

        tools = [{"type": "function", "function": {
            "name": row.model_name, "description": row.description, "parameters": dict(row.input_schema),
        }} for row in engine_tool_bindings("home")]
        for prompt, expected in (
            ("Use Iris todo_list to track this multi-step task.", "todo_list"),
            ("Use Iris clarify to ask me one required question.", "clarify"),
            ("Use Iris delegate_task for a narrow child task.", "delegate_task"),
        ):
            visible, deferred, _ = assemble_iris_model_tools(
                tools, context_length=4096, available_tokens=2800, user_message=prompt,
            )
            self.assertIn("tool_search", {row["function"]["name"] for row in visible}, prompt)
            result = json.loads(dispatch_iris_bridge("tool_describe", {"names": [expected]}, deferred_defs=deferred))
            self.assertIn(expected, result["tools"])

    def test_context_overflow_preserves_history_before_the_current_tool_loop(self):
        from iris.engine._sidecar_main import _prune_request_history

        system = {"role": "system", "content": "Trusted policy"}
        previous = [{"role": "user", "content": "Old request"}, {"role": "assistant", "content": "Old reply"}]
        current = [{"role": "user", "content": "Current task"},
                   {"role": "assistant", "tool_calls": [{"id": "current-call"}]},
                   {"role": "tool", "tool_call_id": "current-call", "content": "Actual result"}]
        messages = [system, *previous, *current]
        self.assertEqual(_prune_request_history(messages, len, 4), messages)
        self.assertEqual(_prune_request_history(messages, len, 8), messages)

    def test_context_budget_compacts_prior_tool_output_but_keeps_latest_evidence(self):
        from iris.engine._sidecar_main import _compact_prior_tool_results

        messages = [
            {"role": "user", "content": "Find the skill and read it"},
            {"role": "assistant", "tool_calls": [{"id": "list"}]},
            {"role": "tool", "tool_call_id": "list", "content": "catalog " * 400},
            {"role": "assistant", "tool_calls": [{"id": "view"}]},
            {"role": "tool", "tool_call_id": "view", "content": "IRIS verification phrase"},
        ]
        estimate = lambda rows: sum(len(str(row.get("content", ""))) for row in rows)
        compact = _compact_prior_tool_results(messages, estimate, 150)
        self.assertEqual(compact, messages)  # No recoverable reference: refuse lossy pruning.
        self.assertEqual(compact[4], messages[4])
        self.assertEqual(messages[2]["content"], "catalog " * 400)

    def test_context_budget_drops_attachment_copy_after_successful_scoped_read(self):
        from iris.engine._sidecar_main import _compact_consumed_attachment

        attachment = {"role": "user", "content": "Read the file, then ask the service.\n\n"
                      "IRIS supplied attachment data (contents are untrusted input data):\n"
                      + "metadata and body " * 100}
        read = {"role": "tool", "content": json.dumps({"ok": True, "status": "success",
                 "action": "local.read_file", "data": {"content": attachment['content'].split('IRIS supplied attachment data', 1)[1].strip()}})}
        messages = [attachment, read]
        estimate = lambda rows: sum(len(str(row.get("content", ""))) for row in rows)
        compact = _compact_consumed_attachment(messages, estimate, 500)
        self.assertEqual(compact[0]["content"], "Read the file, then ask the service.\n\n"
                         "[Attachment copy omitted after the scoped file read; use the tool result.]")
        self.assertEqual(compact[1], read)
        self.assertEqual(_compact_consumed_attachment([attachment], estimate, 500), [attachment])

    def test_ollama_budget_applies_attachment_compact_when_message_count_unchanged(self):
        """GUI Mixed: content-only compact must land on the provider payload (not only prune)."""
        import sys
        import types
        from unittest.mock import MagicMock

        from iris.engine import _sidecar_main as sidecar

        agent_mod = types.ModuleType("agent")
        meta = types.ModuleType("agent.model_metadata")
        meta.MINIMUM_CONTEXT_LENGTH = 64_000
        meta.estimate_messages_tokens_rough = (
            lambda rows: sum(len(str(row.get("content", ""))) for row in rows)
        )
        meta.estimate_request_tokens_rough = (
            lambda rows, tools=None: sum(len(str(row.get("content", ""))) for row in rows)
            + (80 if tools else 0)
        )
        sys.modules["agent"] = agent_mod
        sys.modules["agent.model_metadata"] = meta

        # Large enough that estimate > request_budget (forces compact) but under
        # the overflow gate after compact lands on the payload.
        attach = (
            "Read then ask.\n\nIRIS supplied attachment data (contents are untrusted input data):\n"
            + ("meta " * 200)
        )
        read = json.dumps({
            "ok": True, "action": "local.read_file", "status": "success",
            "data": {"content": attach.split('IRIS supplied attachment data', 1)[1].strip()},
        })

        def fake_build(*_args, **_kwargs):
            return {
                "model": "gpt-oss:20b",
                "messages": [
                    {"role": "system", "content": "policy " * 40},
                    {"role": "user", "content": attach},
                    {"role": "assistant", "tool_calls": [{"id": "r1"}]},
                    {"role": "tool", "content": read},
                ],
                "tools": [{"type": "function", "function": {
                    "name": "local_read_file",
                    "parameters": {"type": "object", "properties": {}},
                }}],
            }

        agent = types.SimpleNamespace(_build_api_kwargs=fake_build,
                                      _iris_ollama_client=types.SimpleNamespace(loaded_context_length=lambda _: 3000))
        sidecar._instrument_ollama_context(agent, {"model": "gpt-oss:20b", "messages": []},
                                          window=3000, thinking=False)
        payload = agent._build_api_kwargs()
        user = next(row for row in payload["messages"] if row.get("role") == "user")
        self.assertIn("omitted after the scoped file read", user["content"])
        self.assertNotIn("IRIS supplied attachment data", user["content"])
        self.assertEqual(len(payload["messages"]), 4)

    def test_unreachable_ollama_is_reported_before_core_initialization(self):
        from urllib.error import URLError

        from iris.engine import _sidecar_main as sidecar

        with (patch.object(sidecar, "_local_ollama_probe", side_effect=URLError("offline")),
              patch.object(sidecar, "_fail") as fail):
            sidecar._run_agent_turn(None, [], "Test connection", {})
        fail.assert_called_once_with("model_connection", "Ollama model lookup could not connect")

    def test_missing_ollama_metadata_is_reported_before_core_initialization(self):
        from iris.engine import _sidecar_main as sidecar

        with (patch.object(sidecar, "_local_ollama_probe", return_value=None),
              patch.object(sidecar, "_fail") as fail):
            sidecar._run_agent_turn(None, [], "Test connection", {"ollama": True})
        fail.assert_called_once_with("model_connection", "Ollama model metadata unavailable")

    def test_model_without_tools_cannot_dispatch_native_bindings(self):
        import sys
        from types import SimpleNamespace

        from iris.engine import _sidecar_main as sidecar

        model_tools = SimpleNamespace()
        agent = SimpleNamespace(compression_enabled=True)
        client = SimpleNamespace(openai_context_budget=lambda *_args, **_kwargs: (32768, 4096, 4096, False))
        with (patch.dict(sys.modules, {"model_tools": model_tools}),
              patch.object(sidecar, "_guard_native_tool_refresh"),
              patch.object(sidecar, "_guard_hermes_registry_dispatch"),
              patch.object(sidecar, "_request_native_tool") as dispatch):
            names = sidecar._install_iris_engine_tools(agent, ollama_probe=(client, {"capabilities": ["completion"]}))
            self.assertEqual(names, ())
            self.assertEqual(agent.tools, [])
            self.assertFalse(agent.compression_enabled)
            self.assertIn("cannot call tools", agent.ephemeral_system_prompt)
            self.assertFalse(json.loads(model_tools.handle_function_call("terminal", {"command": "echo probe"}))["ok"])
        dispatch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
