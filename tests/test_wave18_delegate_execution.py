"""W18-05: delegated work must run under host authority, then settle itself."""

from __future__ import annotations

import time
from threading import Event, Thread

from iris.runtime.delegate_session import DelegateBudget, DelegateSessionRegistry, ParentCtx
from iris.system.control_surface import ActionRegistry
from iris.system.execution_context import bind_host_tool_call_meta, make_execution_context
from iris.ui.control_actions.delegate import register_delegate_actions


def _budget() -> DelegateBudget:
    return DelegateBudget(max_tokens=1024, max_seconds=30, max_children=2, max_depth=2)


def test_spawn_starts_child_and_collects_host_result():
    class Handle:
        def start(self, completed):
            completed("done", "child observed marker")

        def cancel(self):
            pass

    registry = DelegateSessionRegistry(engine_factory=lambda **_: Handle())
    child = registry.spawn(
        ParentCtx("parent-1", frozenset({"ping"})),
        "Observe marker",
        grants={"ping"},
        budget=_budget(),
        depth=0,
    )
    assert child.status == "done"
    assert registry.aggregate("parent-1")[0].result == "child observed marker"


def test_registry_close_waits_for_completed_child_engine_cleanup():
    from iris.engine.types import TurnFinished
    from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
    from iris.runtime.delegate_host import ForkedEngineHandle

    shutdown_entered = Event()
    release_shutdown = Event()

    class ChildEngine:
        def run_turn(self, _turn):
            yield TurnFinished("observed")

        def shutdown(self):
            shutdown_entered.set()
            assert release_shutdown.wait(2), "test did not release shutdown"

    handle = ForkedEngineHandle(
        ChildEngine(), child_id="child-cleanup", task="Report observed", budget=_budget(),
        parent_context=make_execution_context(session_id="parent-cleanup", conversation_id="parent-cleanup",
                                              source="desktop", principal="iris.desktop"),
        model=IrisAgentInferenceTarget(model="local-test", provider="custom"),
    )
    registry = DelegateSessionRegistry(engine_factory=lambda **_: handle)
    registry.spawn(ParentCtx("parent-cleanup", frozenset()), "Report observed",
                   grants=frozenset(), budget=_budget(), depth=0)
    assert shutdown_entered.wait(1)
    drained = Event()
    closer = Thread(target=lambda: (registry.cancel_all(), drained.set()))
    closer.start()
    try:
        assert not drained.wait(0.05), "close returned while completed Child engine still cleaned up"
    finally:
        release_shutdown.set()
        closer.join(2)
    assert drained.is_set()


def test_model_cannot_finish_child_with_forged_result(monkeypatch):
    import iris.ui.control_actions.delegate as delegate_actions

    class Handle:
        def cancel(self):
            pass

    children = DelegateSessionRegistry(engine_factory=lambda **_: Handle())
    monkeypatch.setattr(delegate_actions, "shared_delegate_registry", lambda: children)
    registry = ActionRegistry()
    register_delegate_actions(registry)
    context = make_execution_context(session_id="parent-2", conversation_id="parent-2",
                                     source="desktop", principal="iris.desktop")
    with bind_host_tool_call_meta(execution_context=context):
        spawned = registry.invoke("delegate.manage", {"operation": "spawn", "task": "work", "grants": ["ping"]})
        assert spawned["ok"], spawned
        child_id = spawned["result"]["child_id"]
        forged = registry.invoke("delegate.manage", {"operation": "finish", "child_id": child_id,
                                                     "status": "done", "result": "fabricated success"})
        assert not forged["ok"]
        assert children.get(child_id).status == "running"


def test_model_budget_is_capped_by_host(monkeypatch):
    import iris.ui.control_actions.delegate as delegate_actions

    seen = []

    class Handle:
        def cancel(self):
            pass

    children = DelegateSessionRegistry(engine_factory=lambda **kwargs: seen.append(kwargs) or Handle())
    monkeypatch.setattr(delegate_actions, "shared_delegate_registry", lambda: children)
    registry = ActionRegistry()
    register_delegate_actions(registry)
    context = make_execution_context(session_id="parent-3", conversation_id="parent-3",
                                     source="desktop", principal="iris.desktop")
    with bind_host_tool_call_meta(execution_context=context):
        result = registry.invoke("delegate.manage", {"operation": "spawn", "task": "work", "grants": ["ping"],
                                                     "max_tokens": 100000, "max_seconds": 100000,
                                                     "max_children": 100000, "max_depth": 100000})
    assert result["ok"], result
    budget = seen[0]["budget"]
    assert budget.max_tokens <= 4096
    assert budget.max_seconds <= 300
    assert budget.max_children <= 2
    assert budget.max_depth <= 2


def test_production_fork_runs_distinct_child_and_filters_tools(monkeypatch):
    from iris.engine import runtime
    from iris.engine.types import TurnFinished
    from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
    from iris.runtime.delegate_host import production_engine_factory

    parent_cancel = runtime.CancelToken()
    model = IrisAgentInferenceTarget(model="local-test", provider="custom",
                                     base_url="http://127.0.0.1:11434/v1", ollama=True)
    seen = []
    completed = Event()

    class ChildEngine:
        handler = None
        shutdown_called = False

        def bind_tool_handler(self, handler):
            self.handler = handler

        def run_turn(self, turn):
            seen.append(turn)
            assert self.handler("shell.run", {})["ok"] is False
            assert self.handler("ping", {})["ok"] is True
            yield TurnFinished("child result")

        def shutdown(self):
            self.shutdown_called = True

    child_engine = ChildEngine()

    class ParentEngine:
        def fork(self):
            return child_engine

    monkeypatch.setattr(runtime, "shared_engine", lambda: ParentEngine())
    monkeypatch.setattr(runtime, "current_host_turn_model", lambda: model)
    monkeypatch.setattr(runtime, "current_host_turn_surface", lambda: "home")
    monkeypatch.setattr(runtime, "current_host_turn_cancel", lambda: parent_cancel)
    monkeypatch.setattr(runtime, "current_host_turn_tool_handler",
                        lambda: lambda action, args: {"ok": True, "action": action, "result": {}})
    context = make_execution_context(session_id="parent-live", conversation_id="parent-live",
                                     workspace_id="workspace", source="desktop", principal="iris.desktop")
    with bind_host_tool_call_meta(execution_context=context):
        handle = production_engine_factory(parent_session_id="parent-live", child_id="child-live",
                                           task="Report marker", grants=frozenset({"ping"}),
                                           budget=_budget(), depth=0)
    result = []
    handle.start(lambda status, value: (result.append((status, value)), completed.set()))
    assert completed.wait(3), "child did not finish"
    assert result == [("done", "child result")]
    assert seen[0].execution_context.session_id == "child-live"
    assert seen[0].execution_context.conversation_id == "child-live"
    assert seen[0].model is model
    assert seen[0].cancel is not parent_cancel
    assert child_engine.shutdown_called


def test_parent_cancel_propagates_to_running_child(monkeypatch):
    from iris.engine import runtime
    from iris.engine.types import TurnCancelled
    from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
    from iris.runtime.delegate_host import production_engine_factory

    parent_cancel = runtime.CancelToken()
    finished = Event()
    outcomes = []

    class ChildEngine:
        shutdown_called = False

        def bind_tool_handler(self, _handler):
            pass

        def run_turn(self, turn):
            while not turn.cancel.cancelled():
                time.sleep(0.01)
            yield TurnCancelled()

        def shutdown(self):
            self.shutdown_called = True

    engine = ChildEngine()
    monkeypatch.setattr(runtime, "shared_engine", lambda: type("P", (), {"fork": lambda _: engine})())
    monkeypatch.setattr(runtime, "current_host_turn_model", lambda: IrisAgentInferenceTarget(model="local-test", provider="custom"))
    monkeypatch.setattr(runtime, "current_host_turn_surface", lambda: "home")
    monkeypatch.setattr(runtime, "current_host_turn_cancel", lambda: parent_cancel)
    monkeypatch.setattr(runtime, "current_host_turn_tool_handler", lambda: None)
    context = make_execution_context(session_id="parent-cancel", conversation_id="parent-cancel",
                                     source="desktop", principal="iris.desktop")
    with bind_host_tool_call_meta(execution_context=context):
        handle = production_engine_factory(parent_session_id="parent-cancel", child_id="child-cancel",
                                           task="wait", grants=frozenset(), budget=_budget(), depth=0)
    handle.start(lambda status, value: (outcomes.append((status, value)), finished.set()))
    parent_cancel.cancel()
    assert finished.wait(3)
    assert outcomes == [("cancelled", None)]
    assert engine.shutdown_called


def test_child_time_budget_stops_turn(monkeypatch):
    from iris.engine import runtime
    from iris.engine.types import TurnCancelled
    from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
    from iris.runtime.delegate_host import production_engine_factory

    finished = Event()
    outcomes = []

    class ChildEngine:
        def bind_tool_handler(self, _handler):
            pass

        def run_turn(self, turn):
            while not turn.cancel.cancelled():
                time.sleep(0.01)
            yield TurnCancelled()

        def shutdown(self):
            pass

    monkeypatch.setattr(runtime, "shared_engine", lambda: type("P", (), {"fork": lambda _: ChildEngine()})())
    monkeypatch.setattr(runtime, "current_host_turn_model", lambda: IrisAgentInferenceTarget(model="local-test", provider="custom"))
    monkeypatch.setattr(runtime, "current_host_turn_surface", lambda: "home")
    monkeypatch.setattr(runtime, "current_host_turn_cancel", lambda: runtime.CancelToken())
    monkeypatch.setattr(runtime, "current_host_turn_tool_handler", lambda: None)
    context = make_execution_context(session_id="parent-time", conversation_id="parent-time",
                                     source="desktop", principal="iris.desktop")
    with bind_host_tool_call_meta(execution_context=context):
        handle = production_engine_factory(parent_session_id="parent-time", child_id="child-time",
                                           task="wait", grants=frozenset(),
                                           budget=DelegateBudget(1024, 0.1, 1, 1), depth=0)
    handle.start(lambda status, value: (outcomes.append((status, value)), finished.set()))
    assert finished.wait(3)
    assert outcomes[0][0] == "failed"
    assert "time budget" in outcomes[0][1]["error"]


def test_child_cannot_reset_host_depth_with_model_argument(monkeypatch):
    import iris.ui.control_actions.delegate as delegate_actions

    class Handle:
        def cancel(self):
            pass

    children = DelegateSessionRegistry(engine_factory=lambda **_: Handle())
    monkeypatch.setattr(delegate_actions, "shared_delegate_registry", lambda: children)
    registry = ActionRegistry()
    register_delegate_actions(registry)
    root = make_execution_context(session_id="root-depth", conversation_id="root-depth",
                                  source="desktop", principal="iris.desktop")
    with bind_host_tool_call_meta(execution_context=root):
        first = registry.invoke("delegate.manage", {"operation": "spawn", "task": "first",
                                                     "grants": ["ping"], "max_depth": 1})
    assert first["ok"]
    child_id = first["result"]["child_id"]
    nested = make_execution_context(session_id=child_id, conversation_id=child_id,
                                    source="desktop", principal="iris.desktop")
    with bind_host_tool_call_meta(execution_context=nested):
        second = registry.invoke("delegate.manage", {"operation": "spawn", "task": "second",
                                                      "grants": ["ping"], "depth": 0, "max_depth": 2})
    assert not second["ok"]
    assert "depth" in second["error"]


def test_delegate_scoped_engine_does_not_offer_mcp_bindings(tmp_path, monkeypatch):
    from iris.engine import runtime
    from iris.engine.types import (
        CancelToken, ChatTranscript, EngineHome, EngineReady, InternalSidecar,
        StatelessTurn, TurnFinished,
    )
    from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
    from iris.mcp.native_manager import NativeMCPManager

    source = InternalSidecar(EngineHome(tmp_path))
    engine = runtime.Engine(source)
    engine.bind_tool_handler(lambda action, args: {"ok": True, "action": action})
    engine.ensure_ready = lambda: EngineReady(source, "ready")
    engine._child = type("Child", (), {"pid": 1, "poll": lambda _: None})()
    engine._write_turn = lambda *_args, **_kwargs: None
    engine._read_turn_events = lambda *_args, **_kwargs: iter([TurnFinished("ok")])
    monkeypatch.setattr(runtime, "_bind_terminal_udp",
                        lambda: (type("Sock", (), {"close": lambda _: None})(), 12345))
    monkeypatch.setattr(NativeMCPManager, "model_bindings",
                        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("MCP exposed")))
    context = make_execution_context(session_id="child-mcp", conversation_id="child-mcp",
                                     permission_scope="delegate", source="desktop", principal="iris.desktop")
    turn = StatelessTurn(
        transcript=ChatTranscript.parse([{"role": "user", "content": "say ok"}]),
        model=IrisAgentInferenceTarget(model="local-test", provider="custom"),
        cancel=CancelToken(), speak_surface="home", execution_context=context,
    )
    assert list(engine.run_turn(turn)) == [TurnFinished("ok")]


def test_child_sidecar_hides_ungranted_speak_schemas(monkeypatch):
    import sys
    from types import ModuleType, SimpleNamespace

    from iris.engine import _sidecar_main as sidecar

    fake_tools = ModuleType("model_tools")
    monkeypatch.setitem(sys.modules, "model_tools", fake_tools)
    monkeypatch.setattr(sidecar, "_guard_native_tool_refresh", lambda: None)
    monkeypatch.setattr(sidecar, "_guard_hermes_registry_dispatch", lambda: None)
    agent = SimpleNamespace(tools=[], valid_tool_names=set())
    installed = sidecar._install_iris_engine_tools(
        agent,
        surface="home",
        bridge_context={"allowed_actions": ["local.search_files"]},
    )
    assert installed == ("search_files",)
    assert {row["function"]["name"] for row in agent.tools} <= {
        "search_files", "tool_search", "tool_describe", "tool_call",
    }
    assert {row["function"]["name"] for row in agent._iris_deferred_tool_defs} <= {"search_files"}
    assert set(agent._iris_native_tool_bindings) == {"search_files"}


def test_spawn_rejects_already_cancelled_parent(monkeypatch):
    from iris.engine import runtime
    import iris.ui.control_actions.delegate as delegate_actions

    cancel = runtime.CancelToken()
    cancel.cancel()
    monkeypatch.setattr(runtime, "current_host_turn_cancel", lambda: cancel)
    forks = []
    children = DelegateSessionRegistry(engine_factory=lambda **_: forks.append(True) or object())
    monkeypatch.setattr(delegate_actions, "shared_delegate_registry", lambda: children)
    registry = ActionRegistry()
    register_delegate_actions(registry)
    context = make_execution_context(session_id="parent-stopped", conversation_id="parent-stopped",
                                     source="desktop", principal="iris.desktop")
    with bind_host_tool_call_meta(execution_context=context):
        result = registry.invoke("delegate.manage", {"operation": "spawn", "task": "late child"})
    assert result["ok"] is False
    assert "cancel" in result["error"]
    assert forks == []


def test_failed_child_start_closes_fork():
    handle = type("Handle", (), {
        "cancelled": False,
        "start": lambda self, _completed: (_ for _ in ()).throw(RuntimeError("startup failed")),
        "cancel": lambda self: setattr(self, "cancelled", True),
    })()
    registry = DelegateSessionRegistry(engine_factory=lambda **_: handle)
    try:
        registry.spawn(ParentCtx("parent-start", frozenset()), "task", grants=frozenset(),
                       budget=_budget(), depth=0)
    except RuntimeError:
        pass
    else:
        raise AssertionError("startup failure must surface")
    assert handle.cancelled
    assert registry.aggregate("parent-start") == []


def test_model_schema_excludes_host_owned_completion():
    from iris.infrastructure.speak_capability import PHASE4_ALLOWLIST

    grant = PHASE4_ALLOWLIST.grant("delegate.manage")
    assert grant is not None
    fields = grant.parameters["properties"]
    assert fields["operation"]["enum"] == ["spawn", "cancel", "aggregate"]
    assert not {"status", "result", "depth"} & fields.keys()
    assert fields["max_tokens"]["maximum"] == 4096


def test_fork_started_after_parent_cancel_never_runs_child():
    from iris.engine.types import CancelToken
    from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
    from iris.runtime.delegate_host import ForkedEngineHandle

    parent_cancel = CancelToken()
    parent_cancel.cancel()

    class ChildEngine:
        shutdown_called = False

        def run_turn(self, _turn):
            raise AssertionError("cancelled parent must not run child")

        def shutdown(self):
            self.shutdown_called = True

    engine = ChildEngine()
    context = make_execution_context(session_id="parent-late", conversation_id="parent-late",
                                     source="desktop", principal="iris.desktop")
    handle = ForkedEngineHandle(engine, child_id="child-late", task="task", budget=_budget(),
                               parent_context=context,
                               model=IrisAgentInferenceTarget(model="local-test", provider="custom"),
                               parent_cancel=parent_cancel)
    results = []
    handle.start(lambda status, value: results.append((status, value)))
    assert results == [("cancelled", None)]
    assert engine.shutdown_called


def test_reset_registry_cancels_live_child():
    from iris.runtime.delegate_host import reset_delegate_registry

    class Handle:
        cancelled = False

        def cancel(self):
            self.cancelled = True

    handle = Handle()
    registry = reset_delegate_registry(engine_factory=lambda **_: handle)
    registry.spawn(ParentCtx("reset-parent", frozenset()), "task", grants=frozenset(),
                   budget=_budget(), depth=0)
    reset_delegate_registry()
    assert handle.cancelled
