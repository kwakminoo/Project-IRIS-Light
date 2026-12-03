"""채팅 요청은 슬롯 모델을 유지하고, provider가 있으면 광고 이름으로 바꾸지 않는다."""

from __future__ import annotations

import json
import sys
from unittest import TestCase
from unittest.mock import patch

from PyQt6.QtWidgets import QApplication

_APP = QApplication.instance() or QApplication(sys.argv)

from pathlib import Path  # noqa: E402

from iris.engine import (  # noqa: E402
    ContentDelta,
    EngineHome,
    InternalSidecar,
    TurnFinished,
)
from iris.infrastructure.iris_agent_client import IrisAgentClient, IrisAgentInferenceTarget  # noqa: E402
from iris.runtime.chat_run_slot import ChatRunSlot, choose_turn_model  # noqa: E402
from iris.ui.workers.backend_call import BACKEND_AGENT, BackendRoute, collect_reply  # noqa: E402
from iris.ui.workers.iris_agent_workers import IrisAgentChatWorker  # noqa: E402


def _slot() -> ChatRunSlot:
    return ChatRunSlot(conversation_id=1)


class ChooseTurnModelTests(TestCase):
    def test_followthrough_keeps_stored_model_and_skips_picker(self) -> None:
        slot = _slot()
        slot.inference_model = "model-x"

        def picker() -> str:
            raise AssertionError("picker")

        self.assertEqual(choose_turn_model(slot, picker, followthrough=True), "model-x")
        self.assertEqual(slot.inference_model, "model-x")

    def test_user_turn_stores_picker_over_previous(self) -> None:
        slot = _slot()
        slot.inference_model = "model-x"
        chosen = choose_turn_model(slot, lambda: "model-y", followthrough=False)
        self.assertEqual(chosen, "model-y")
        self.assertEqual(slot.inference_model, "model-y")

    def test_empty_slot_followthrough_uses_picker_once(self) -> None:
        slot = _slot()
        chosen = choose_turn_model(slot, lambda: "model-z", followthrough=True)
        self.assertEqual(chosen, "model-z")
        self.assertEqual(slot.inference_model, "model-z")


class _Body:
    def __init__(self, raw: bytes) -> None:
        self._raw = raw

    def __iter__(self):
        yield self._raw

    def __enter__(self):
        return self

    def __exit__(self, *_args) -> bool:
        return False


class StreamChatProviderTests(TestCase):
    def _capture(self, client: IrisAgentClient, *, provider: str) -> dict:
        captured: dict = {}

        def fake_open(req, timeout=0):
            captured["body"] = json.loads(req.data.decode())
            captured["headers"] = {key.lower(): value for key, value in req.header_items()}
            return _Body(b"data: [DONE]\n\n")

        with (
            patch.object(client, "list_models", return_value=["hermes-agent"]) as listed,
            patch("iris.infrastructure.iris_agent_client.urlopen", fake_open),
        ):
            list(client.stream_chat("gemma-a", [{"role": "user", "content": "hi"}], provider=provider))
        captured["listed"] = listed.call_count
        return captured

    def test_provider_keeps_requested_model(self) -> None:
        client = IrisAgentClient("http://127.0.0.1:9/v1", api_key="not-a-real-key")
        captured = self._capture(client, provider="custom")
        self.assertEqual(captured["body"]["model"], "gemma-a")
        self.assertEqual(captured["body"]["provider"], "custom")
        self.assertNotIn("api_key", captured["body"])
        self.assertNotIn("x-hermes-session-id", captured["headers"])
        self.assertEqual(captured["listed"], 0)

    def test_without_provider_advertised_name_wins(self) -> None:
        client = IrisAgentClient("http://127.0.0.1:9/v1", api_key="not-a-real-key")
        captured = self._capture(client, provider="")
        self.assertEqual(captured["body"]["model"], "hermes-agent")
        self.assertNotIn("provider", captured["body"])
        self.assertEqual(captured["listed"], 1)


class _FakeClient:
    def __init__(self, *_args, **_kwargs) -> None:
        self.set_calls = 0
        self.seen: list[tuple[str, str]] = []
        self.kwargs: list[dict] = []

    def set_inference_model(self, *_args, **_kwargs) -> None:
        self.set_calls += 1

    def stream_chat(self, model, messages, **kwargs):
        self.seen.append((model, str(kwargs.get("provider") or "")))
        self.kwargs.append(dict(kwargs))
        yield {"content": "ok", "tool_progress": None, "done": True}


class _RecordingEngine:
    def __init__(self) -> None:
        self.source = InternalSidecar(
            home=EngineHome(Path.home() / ".iris-light" / "engine")
        )
        self.seen: list[tuple[str, str]] = []

    def fork(self):
        return self

    def bind_tool_handler(self, _handler) -> None:
        return None

    def shutdown(self) -> None:
        return None

    def run_turn(self, turn):
        model = str(getattr(turn.model, "model", "") or "")
        provider = str(getattr(turn.model, "provider", "") or "")
        self.seen.append((model, provider))
        yield ContentDelta("ok")
        yield TurnFinished("ok")


class ChatWorkerModelTests(TestCase):
    def test_two_targets_keep_requested_model_on_sidecar(self) -> None:
        engine = _RecordingEngine()
        targets = (
            IrisAgentInferenceTarget(model="gemma-a", provider="custom", display="A"),
            IrisAgentInferenceTarget(model="gemma-b", provider="openrouter", display="B"),
        )
        with patch("iris.ui.workers.iris_agent_workers.shared_engine", return_value=engine):
            for target in targets:
                worker = IrisAgentChatWorker(
                    target.label,
                    [{"role": "user", "content": "hi"}],
                    target=target,
                )
                worker.run()
        self.assertEqual(engine.seen, [("gemma-a", "custom"), ("gemma-b", "openrouter")])


class SideCallHermesTests(TestCase):
    def test_title_path_does_not_write_gateway_config(self) -> None:
        """Title/summary side-call uses collect_reply; agent→API remap, no gateway client."""
        target = IrisAgentInferenceTarget(
            model="vendor/internal-v3",
            provider="custom",
            display="friendly",
            base_url="http://127.0.0.1:9/v1",
            api_key="gateway-auth",
        )
        route = BackendRoute(
            backend=BACKEND_AGENT,
            model="api:ab12:friendly",
            api_key="gateway-auth",
            target=target,
        )
        seen: list[tuple[str, str, str]] = []

        def _fake_api(api_route, messages, timeout_sec, stop, request_observer=None):
            seen.append((api_route.model, api_route.base_url, api_route.api_key))
            return "ok"

        with (
            patch("iris.ui.workers.backend_call._api", side_effect=_fake_api),
            patch("iris.infrastructure.iris_agent_client.IrisAgentClient") as client_cls,
        ):
            text = collect_reply(route, [{"role": "user", "content": "제목"}])
        self.assertEqual(text, "ok")
        self.assertEqual(seen, [("vendor/internal-v3", "http://127.0.0.1:9/v1", "gateway-auth")])
        client_cls.assert_not_called()
