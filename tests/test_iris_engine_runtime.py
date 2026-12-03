from __future__ import annotations

from pathlib import Path
from queue import Queue
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from iris.engine import (
    CancelToken,
    ChatTranscript,
    ContentDelta,
    Engine,
    EngineError,
    EngineErrorCode,
    EngineFailed,
    EngineHome,
    EngineReady,
    InternalSidecar,
    StatelessTurn,
    TurnCancelled,
    TurnFailed,
    TurnFinished,
    parse_engine_source,
    shared_engine,
)
from iris.engine.runtime import _turn_api_key, reset_shared_engine
from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget


def _turn(*, cancelled: bool = False) -> StatelessTurn:
    token = CancelToken()
    if cancelled:
        token.cancel()
    return StatelessTurn(
        transcript=ChatTranscript.parse([{"role": "user", "content": "hi"}]),
        model=IrisAgentInferenceTarget(model="llama3.2", provider="custom"),
        cancel=token,
    )


class SharedEngineTests(TestCase):
    def setUp(self) -> None:
        reset_shared_engine()

    def tearDown(self) -> None:
        reset_shared_engine()

    def test_shared_engine_is_public_and_reset_is_not(self) -> None:
        import iris.engine as engine

        self.assertIn("shared_engine", engine.__all__)
        self.assertIn("Engine", engine.__all__)
        self.assertIn("EngineReady", engine.__all__)
        self.assertIn("EngineFailed", engine.__all__)
        self.assertNotIn("reset_shared_engine", engine.__all__)

    def test_shared_engine_returns_the_same_object(self) -> None:
        first = shared_engine()
        second = shared_engine()
        self.assertIs(first, second)

    def test_shutdown_twice_does_not_raise(self) -> None:
        engine = shared_engine()
        engine.shutdown()
        engine.shutdown()

    def test_fork_keeps_source_but_owns_an_independent_sidecar(self) -> None:
        engine = shared_engine()
        fork = engine.fork()
        self.assertIsNot(fork, engine)
        self.assertIs(fork.source, engine.source)
        self.assertIsNone(fork._child)
        self.assertIsNone(engine._child)


class EngineReadyStubTests(TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.home = EngineHome(Path(self._tmp.name))
        self._install = patch("iris.engine.runtime.install_into")
        self.install = self._install.start()
        self.addCleanup(self._install.stop)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _internal(self) -> InternalSidecar:
        return InternalSidecar(home=self.home)

    def test_new_selection_takes_effect_after_active_turn(self) -> None:
        engine = Engine(self._internal())
        old = SimpleNamespace(args=["old-python"], poll=lambda: None, wait=lambda **_: 0)
        new = SimpleNamespace(args=["new-python"], poll=lambda: None)
        engine._child = old
        engine._turn_active = True
        with (
            patch("iris.engine.runtime.engine_python", return_value=Path("new-python")) as selected,
            patch("iris.engine.runtime.probe_engine_python", return_value=None),
            patch("iris.engine.runtime._spawn_sidecar", return_value=(new, 42)) as spawn,
            patch("iris.engine.runtime._send_stop") as stop,
            patch("iris.engine.runtime._terminate_child"),
        ):
            self.assertIsInstance(engine.ensure_ready(), EngineReady)
            self.assertIs(engine._child, old)
            selected.assert_not_called()
            stop.assert_not_called()
            spawn.assert_not_called()
            engine._turn_active = False
            self.assertIsInstance(engine.ensure_ready(), EngineReady)
            stop.assert_called_once_with(old)
            spawn.assert_called_once_with(self.home, python=Path("new-python"))
            self.assertIs(engine._child, new)

    def test_ensure_ready_on_fresh_sidecar_is_not_installed(self) -> None:
        engine = Engine(self._internal())
        result = engine.ensure_ready()
        self.assertIsInstance(result, EngineFailed)
        self.assertEqual(result.error.code, EngineErrorCode.NOT_INSTALLED)
        self.assertTrue(result.user_message)

    def test_run_turn_yields_one_turn_failed(self) -> None:
        engine = Engine(self._internal())
        events = list(engine.run_turn(_turn()))
        self.assertEqual(len(events), 1)
        self.assertIsInstance(events[0], TurnFailed)
        assert isinstance(events[0], TurnFailed)
        self.assertEqual(events[0].error.code, EngineErrorCode.NOT_INSTALLED)

    def test_wrong_python_requests_one_repair_before_failing(self) -> None:
        wrong = EngineError(EngineErrorCode.WRONG_PYTHON, "base interpreter removed")
        spawn_fail = EngineFailed(EngineError(EngineErrorCode.SPAWN_FAILED, "probe"))
        engine = Engine(self._internal())
        probes = iter((wrong, None))
        with (
            patch(
                "iris.engine.runtime.probe_engine_python",
                side_effect=lambda _home, **_kwargs: next(probes),
            ),
            patch("iris.engine.runtime._spawn_sidecar", return_value=spawn_fail),
        ):
            result = engine.ensure_ready()
        self.install.assert_called_once_with(self.home)
        self.assertIs(result, spawn_fail)

    def test_cancelled_turn_yields_turn_cancelled(self) -> None:
        engine = Engine(self._internal())
        events = list(engine.run_turn(_turn(cancelled=True)))
        self.assertEqual(events, [TurnCancelled()])

    def test_terminal_datagram_does_not_discard_queued_delta(self) -> None:
        engine = Engine(self._internal())
        lines = Queue()
        lines.put('{"t":"delta","text":"hello"}\n')
        udp = SimpleNamespace(
            recvfrom=lambda _size: (b'{"t":"done","text":"hello"}', None),
            close=lambda: None,
        )
        with patch.object(engine, "_stdout_lines", return_value=lines):
            events = list(engine._read_turn_events(object(), CancelToken(), udp_sock=udp))
        self.assertEqual(events[0], ContentDelta("hello"))
        self.assertEqual(events[-1].text, "hello")
        self.assertEqual(events[-1].host_validation["verification_status"], "unreported")

    def test_mid_turn_cancel_kills_child_and_yields_cancelled(self) -> None:
        from unittest.mock import MagicMock

        engine = Engine(self._internal())
        fake = MagicMock()
        fake.poll.return_value = None
        engine._child = fake
        token = CancelToken()
        turn = StatelessTurn(
            transcript=ChatTranscript.parse([{"role": "user", "content": "hi"}]),
            model=IrisAgentInferenceTarget(model="llama3.2", provider="custom"),
            cancel=token,
        )

        def read(*_a, **_k):
            token.cancel()
            return ""

        fake.stdout.readline.side_effect = read

        order: list[str] = []

        def on_stop(*_a, **_k):
            order.append("stop")

        def on_forget(*_a, **_k):
            order.append("forget")

        with (
            patch.object(
                engine,
                "ensure_ready",
                return_value=EngineReady(self._internal(), "ready"),
            ),
            patch.object(engine, "_write_turn"),
            patch("iris.engine.runtime._send_stop", side_effect=on_stop),
            patch.object(engine, "_forget_child", side_effect=on_forget),
        ):
            events = list(engine.run_turn(turn))
        self.assertEqual(events, [TurnCancelled()])
        self.assertEqual(order, ["stop", "forget"])

    def test_ollama_turn_sends_compat_api_key(self) -> None:
        turn = StatelessTurn(
            transcript=ChatTranscript.parse([{"role": "user", "content": "hi"}]),
            model=IrisAgentInferenceTarget(
                model="gemma4:e2b",
                provider="custom",
                base_url="http://127.0.0.1:11434/v1",
            ),
            cancel=CancelToken(),
        )
        self.assertEqual(_turn_api_key(turn), "ollama")
        keyed = StatelessTurn(
            transcript=turn.transcript,
            model=IrisAgentInferenceTarget(
                model="gpt",
                provider="custom",
                base_url="https://api.example/v1",
                api_key="sk-user",
            ),
            cancel=CancelToken(),
        )
        self.assertEqual(_turn_api_key(keyed), "sk-user")


class ParseEngineSourceTests(TestCase):
    def test_default_is_internal_sidecar(self) -> None:
        source = parse_engine_source(object())
        self.assertIsInstance(source, InternalSidecar)
        assert isinstance(source, InternalSidecar)
        from iris.infrastructure.agent_runtime import iris_agent_home

        self.assertEqual(source.home, iris_agent_home())
        self.assertTrue(source.kill_on_shutdown)

    def test_external_flag_no_longer_selects_gateway(self) -> None:
        source = parse_engine_source(
            SimpleNamespace(
                hermes_external_gateway=True,
                agent_base_url="http://127.0.0.1:8642/v1",
                agent_api_key="k",
            )
        )
        self.assertIsInstance(source, InternalSidecar)
        assert isinstance(source, InternalSidecar)
        self.assertTrue(source.kill_on_shutdown)
        Engine(source).shutdown()

    def test_user_message_covers_each_code(self) -> None:
        for code in EngineErrorCode:
            message = EngineError(code, "detail").user_message
            self.assertTrue(message)
            self.assertIsInstance(message, str)
