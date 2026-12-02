from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from unittest import TestCase

from iris.engine.types import (
    ContentDelta,
    EngineErrorCode,
    ToolProgress,
    TurnCancelled,
    TurnFailed,
    TurnFinished,
)
from iris.engine._sidecar import parse_turn_event

_ROOT = Path(__file__).resolve().parents[1]
_SIDECAR_MAIN = _ROOT / "iris" / "engine" / "_sidecar_main.py"
_CREATE = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _child_env(**overrides: str) -> dict[str, str]:
    env = os.environ.copy()
    env.pop("IRIS_ENGINE_GUI_PYTHON", None)
    env.pop("IRIS_ENGINE_ALLOW_GUI", None)
    env.pop("IRIS_ENGINE_LOG", None)
    env["PYTHONUNBUFFERED"] = "1"
    env.update(overrides)
    return env


def _run_sidecar_main(
    env: dict[str, str], *extra: str, isolated: bool = False
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *(("-S",) if isolated else ()), str(_SIDECAR_MAIN), *extra],
        capture_output=True,
        text=True,
        input="",
        env=env,
        cwd=str(_ROOT),
        timeout=10,
        creationflags=_CREATE,
    )


class ParseTurnEventTests(TestCase):
    def test_unknown_name_is_protocol_and_does_not_raise(self) -> None:
        try:
            event = parse_turn_event({"t": "nope"})
        except Exception as exc:
            self.fail(f"parse_turn_event raised {exc!r}")
        self.assertIsInstance(event, TurnFailed)
        assert isinstance(event, TurnFailed)
        self.assertEqual(event.error.code, EngineErrorCode.PROTOCOL)

    def test_missing_name_or_non_dict_is_protocol(self) -> None:
        missing = parse_turn_event({})
        self.assertIsInstance(missing, TurnFailed)
        assert isinstance(missing, TurnFailed)
        self.assertEqual(missing.error.code, EngineErrorCode.PROTOCOL)
        broken = parse_turn_event("not-a-dict")  # type: ignore[arg-type]
        self.assertIsInstance(broken, TurnFailed)
        assert isinstance(broken, TurnFailed)
        self.assertEqual(broken.error.code, EngineErrorCode.PROTOCOL)

    def test_parse_delta_done_cancel_fail(self) -> None:
        self.assertEqual(parse_turn_event({"t": "delta", "text": "hi"}), ContentDelta("hi"))
        self.assertEqual(parse_turn_event({"t": "done", "text": "bye"}), TurnFinished("bye"))
        self.assertEqual(parse_turn_event({"t": "cancel"}), TurnCancelled())
        failed = parse_turn_event({"t": "fail", "code": "spawn_failed", "detail": "boom"})
        self.assertIsInstance(failed, TurnFailed)
        assert isinstance(failed, TurnFailed)
        self.assertEqual(failed.error.code, EngineErrorCode.SPAWN_FAILED)
        self.assertEqual(failed.error.detail, "boom")

    def test_tool_aliases_and_unknown_fail_code(self) -> None:
        self.assertEqual(parse_turn_event({"t": "tool", "label": "read"}), ToolProgress("read"))
        self.assertEqual(
            parse_turn_event({"t": "tool_progress", "label": "read"}),
            ToolProgress("read"),
        )
        failed = parse_turn_event({"t": "fail", "code": "nope", "detail": "x"})
        self.assertIsInstance(failed, TurnFailed)
        assert isinstance(failed, TurnFailed)
        self.assertEqual(failed.error.code, EngineErrorCode.UNKNOWN)


class SidecarMainTests(TestCase):
    def test_hello_when_log_file_is_unwritable(self) -> None:
        proc = _run_sidecar_main(_child_env(IRIS_ENGINE_LOG=str(_ROOT)))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        first = json.loads(proc.stdout.splitlines()[0])
        self.assertEqual(first["t"], "hello")
        self.assertTrue(first["ok"])

    def test_gui_python_exits_2(self) -> None:
        proc = _run_sidecar_main(_child_env(IRIS_ENGINE_GUI_PYTHON=sys.executable))
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn('"t": "hello"', proc.stdout)
        self.assertNotIn('"t":"hello"', proc.stdout)

    def test_hello_when_not_gui_python(self) -> None:
        proc = _run_sidecar_main(_child_env())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = [line for line in proc.stdout.splitlines() if line.strip()]
        self.assertTrue(lines, "stdout must carry the hello line")
        first = json.loads(lines[0])
        self.assertEqual(first["t"], "hello")
        self.assertTrue(first["ok"])
        self.assertGreater(first["pid"], 0)

    def test_hello_without_site_packages(self) -> None:
        proc = _run_sidecar_main(_child_env(), isolated=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        first = json.loads(proc.stdout.splitlines()[0])
        self.assertEqual(first["t"], "hello")
        self.assertTrue(first["ok"])

    def test_hello_when_gui_python_is_a_different_path(self) -> None:
        proc = _run_sidecar_main(_child_env(IRIS_ENGINE_GUI_PYTHON=str(_ROOT / "not-python")))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        first = json.loads(proc.stdout.splitlines()[0])
        self.assertEqual(first["t"], "hello")
        self.assertTrue(first["ok"])


class SidecarExportTests(TestCase):
    def test_chat_prompt_uses_native_function_names(self) -> None:
        source = (_ROOT / "iris" / "ui" / "window" / "main_window.py").read_text(
            encoding="utf-8"
        )
        prompt = source.split('"Iris Light UI control:', 1)[1].split(
            "from iris.browser.observation", 1
        )[0]
        self.assertNotIn("iris_invoke", prompt)
        self.assertIn("workspace_open_email", prompt)
        self.assertIn("project_run", prompt)

    def test_chat_prompt_actions_are_exposed_as_engine_tools(self) -> None:
        from iris.infrastructure.speak_capability import (
            PHASE4_ALLOWLIST,
            engine_tool_name,
            engine_tool_schemas,
        )

        source = (_ROOT / "iris" / "ui" / "window" / "main_window.py").read_text(
            encoding="utf-8"
        )
        prompt = source.split('"Iris Light UI control:', 1)[1].split(
            "from iris.browser.observation", 1
        )[0]
        catalog = {
            row["name"]
            for row in json.loads(
                (_ROOT / "iris" / "ui" / "control_actions" / "action_catalog.json").read_text(
                    encoding="utf-8"
                )
            )
        }
        advertised = set(re.findall(r"\b[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*\b", prompt)) & catalog
        exposed = {schema["name"] for schema in engine_tool_schemas()}
        missing = sorted(action for action in advertised if engine_tool_name(action) not in exposed)
        self.assertEqual(missing, [])
        self.assertEqual(PHASE4_ALLOWLIST.grant("workspace.open_email").kind.value, "surface")

    def test_iris_skills_use_exposed_native_tools(self) -> None:
        from iris.infrastructure.speak_capability import engine_tool_name, engine_tool_schemas

        catalog = {
            row["name"]
            for row in json.loads(
                (_ROOT / "iris" / "ui" / "control_actions" / "action_catalog.json").read_text(
                    encoding="utf-8"
                )
            )
        }
        exposed = {schema["name"] for schema in engine_tool_schemas()}
        missing: set[str] = set()
        for path in (_ROOT / "integrations" / "hermes-skills" / "iris-control").glob(
            "*/SKILL.md"
        ):
            content = path.read_text(encoding="utf-8")
            for obsolete in ("iris_invoke", "iris_get_state", "iris_get_catalog"):
                self.assertNotIn(obsolete, content, path.name)
            self.assertNotRegex(content, r"\biris\.(?:session|wiki|mail|calendar|ide|project)\.")
            actions = set(re.findall(r"\b[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*\b", content)) & catalog
            missing.update(action for action in actions if engine_tool_name(action) not in exposed)
        self.assertEqual(sorted(missing), [])

    def test_memory_nudge_names_match_registered_tools(self) -> None:
        from iris.infrastructure.speak_capability import PHASE4_ALLOWLIST, engine_tool_name
        from iris.system.iris_agent_memory_nudge import _BLOCK

        catalog = {
            row["name"]
            for row in json.loads(
                (_ROOT / "iris" / "ui" / "control_actions" / "action_catalog.json").read_text(
                    encoding="utf-8"
                )
            )
        }
        exposed = {grant.action for grant in PHASE4_ALLOWLIST.grants}
        advertised = set(re.findall(r"\b[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*\b", _BLOCK)) & catalog
        self.assertEqual(sorted(advertised - exposed), [])
        # artifact.read is dispatched by Engine with session authorization, never the UI catalog.
        self.assertEqual(sorted(exposed - catalog), ["artifact.read"])
        self.assertNotIn("iris_shell", _BLOCK)
        self.assertIn(engine_tool_name("workspace.open_email"), _BLOCK)

    def test_email_workspace_tool_reaches_control_surface(self) -> None:
        from iris.infrastructure.speak_capability import PHASE4_ALLOWLIST, SpeakTools

        class Surface:
            calls: list[tuple[str, dict]] = []

            def invoke(self, action: str, args: dict) -> dict:
                self.calls.append((action, args))
                return {"ok": True, "result": {"workspace_mode": "email"}}

        surface = Surface()
        result = SpeakTools(PHASE4_ALLOWLIST, surface=surface).invoke(
            "workspace.open_email", {}
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.data["workspace_mode"], "email")
        self.assertEqual(surface.calls, [("workspace.open_email", {})])

    def test_engine_tool_names_are_provider_safe_and_reversible(self) -> None:
        from iris.infrastructure.speak_capability import (
            PHASE4_ALLOWLIST,
            engine_tool_action,
            engine_tool_bindings,
            engine_tool_schemas,
        )

        schemas = engine_tool_schemas()
        self.assertEqual({schema["name"] for schema in schemas}, {binding.model_name for binding in engine_tool_bindings()})
        for schema in schemas:
            name = schema["name"]
            self.assertRegex(name, re.compile(r"^[A-Za-z0-9_-]+$"))
            self.assertIsNotNone(PHASE4_ALLOWLIST.grant(engine_tool_action(name)))
        self.assertEqual(engine_tool_action("settings_get"), "settings.get")

    def test_private_names_stay_off_all(self) -> None:
        import iris.engine as engine

        self.assertNotIn("IRIS_ENGINE_TOOLS", engine.__all__)
        self.assertNotIn("_sidecar", engine.__all__)
        self.assertNotIn("parse_turn_event", engine.__all__)
        self.assertFalse(hasattr(engine, "parse_turn_event"))
