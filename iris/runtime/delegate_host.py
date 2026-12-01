"""Host-owned child turns for DelegateSession over an independent Engine fork."""

from __future__ import annotations

import atexit
import threading
import time
from dataclasses import replace
from typing import Any

from iris.runtime.delegate_session import DelegateSessionRegistry, EngineFactory
from iris.system.execution_context import ExecutionContext, host_execution_context

_lock = threading.RLock()
_registry: DelegateSessionRegistry | None = None


class ForkedEngineHandle:
    """Run one child turn, enforce its tool grants, and own its completion."""

    def __init__(
        self, engine: Any, *, child_id: str = "", task: str = "",
        grants: frozenset[str] = frozenset(), budget: Any = None,
        parent_context: ExecutionContext | None = None, model: Any = None,
        surface: str = "home", parent_cancel: Any = None,
        parent_tool_handler: Any = None,
    ) -> None:
        self._engine = engine
        self._child_id = child_id
        self._task = task
        self._grants = grants
        self._budget = budget
        self._parent_context = parent_context
        self._model = model
        self._surface = surface
        self._parent_cancel = parent_cancel
        self._parent_tool_handler = parent_tool_handler
        self._cancel_token: Any = None
        self._finished = threading.Event()
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._complete: Any = None
        self._thread: threading.Thread | None = None

    def start(self, completed: Any) -> None:
        self._complete = completed
        if self._parent_cancel is not None and self._parent_cancel.cancelled():
            self._settle("cancelled", None)
            self.cancel()
            return
        if self._model is None or self._parent_context is None or self._budget is None:
            self._settle("failed", {"error": "trusted parent turn unavailable"})
            self.cancel()
            return
        self._thread = threading.Thread(target=self._run, daemon=True, name=f"iris-delegate-{self._child_id[:8]}")
        self._thread.start()

    def _settle(self, status: str, result: Any) -> None:
        with self._lock:
            if self._finished.is_set():
                return
            self._finished.set()
        if self._complete is not None:
            self._complete(status, result)

    def _tool(self, action: str, args: dict[str, object]) -> dict[str, object]:
        if action not in self._grants or self._parent_tool_handler is None:
            return {"ok": False, "error": "delegate tool scope denied", "error_code": "permission_denied"}
        return self._parent_tool_handler(action, args)

    def _watch(self, deadline: float) -> None:
        while not self._finished.wait(0.2):
            if self._parent_cancel is not None and self._parent_cancel.cancelled():
                self._settle("cancelled", None)
                self.cancel()
                return
            if time.monotonic() >= deadline:
                self._settle("failed", {"error": "delegate time budget exceeded"})
                self.cancel()
                return

    def _run(self) -> None:
        try:
            self._run_turn()
        except Exception as exc:
            self._settle("failed", {"error": str(exc)[:300] or type(exc).__name__})
        finally:
            self._engine.shutdown()

    def _run_turn(self) -> None:
        from iris.engine.types import (
            CancelToken, ChatTranscript, ContentDelta, ReasoningDelta,
            StatelessTurn, TurnCancelled, TurnFailed, TurnFinished,
        )

        self._cancel_token = CancelToken()
        if self._stop.is_set():
            self._cancel_token.cancel()
            self._settle("cancelled", None)
            return
        deadline = time.monotonic() + float(self._budget.max_seconds)
        threading.Thread(target=self._watch, args=(deadline,), daemon=True,
                         name=f"iris-delegate-watch-{self._child_id[:8]}").start()
        context = replace(
            self._parent_context,
            session_id=self._child_id, conversation_id=self._child_id,
            turn_id="", tool_call_id="", request_id="", run_id="",
            surface=self._surface, permission_scope="delegate",
        )
        transcript = ChatTranscript.parse([
            {"role": "system", "content": "Complete only the delegated task. Use only granted tools and report observed results."},
            {"role": "user", "content": self._task},
        ])
        turn = StatelessTurn(
            transcript=transcript, model=self._model, cancel=self._cancel_token,
            speak_surface=self._surface, session_id=self._child_id,
            workspace_id=context.workspace_id, execution_context=context,
            allowed_actions=self._grants,
        )
        bind = getattr(self._engine, "bind_tool_handler", None)
        if callable(bind):
            bind(self._tool)
        # ponytail: max_tokens is an approximate output-only ceiling (4 chars/token),
        # not a provider-side cap on prompt, reasoning, or tool-call tokens.
        output_chars = 0
        try:
            for event in self._engine.run_turn(turn):
                if isinstance(event, (ContentDelta, ReasoningDelta)):
                    output_chars += len(event.text)
                    if output_chars > int(self._budget.max_tokens) * 4:
                        self._settle("failed", {"error": "delegate output budget exceeded"})
                        self.cancel()
                        break
                elif isinstance(event, TurnFinished):
                    if len(event.text) > int(self._budget.max_tokens) * 4:
                        self._settle("failed", {"error": "delegate output budget exceeded"})
                    else:
                        self._settle("done", event.text)
                    break
                elif isinstance(event, TurnFailed):
                    self._settle("failed", {"error": str(event.error)[:300]})
                    break
                elif isinstance(event, TurnCancelled):
                    self._settle("cancelled", None)
                    break
            if not self._finished.is_set():
                self._settle("failed", {"error": "child turn ended without result"})
        except Exception as exc:
            self._settle("failed", {"error": str(exc)[:300] or type(exc).__name__})

    def cancel(self) -> None:
        self._stop.set()
        if self._cancel_token is not None:
            self._cancel_token.cancel()
        shutdown = getattr(self._engine, "shutdown", None)
        if callable(shutdown):
            try:
                shutdown()
            except Exception:
                pass

    def wait_for_cleanup(self) -> None:
        if self._thread is not None and self._thread is not threading.current_thread():
            self._thread.join()


def production_engine_factory(**kwargs: Any) -> ForkedEngineHandle:
    """Capture the verified parent turn before launching a separate child thread."""
    from iris.engine.runtime import (
        current_host_turn_cancel, current_host_turn_model,
        current_host_turn_surface, current_host_turn_tool_handler, shared_engine,
    )

    child = shared_engine().fork()
    return ForkedEngineHandle(
        child, child_id=str(kwargs.get("child_id") or ""),
        task=str(kwargs.get("task") or ""),
        grants=frozenset(kwargs.get("grants") or ()), budget=kwargs.get("budget"),
        parent_context=host_execution_context(), model=current_host_turn_model(),
        surface=current_host_turn_surface() or "home",
        parent_cancel=current_host_turn_cancel(),
        parent_tool_handler=current_host_turn_tool_handler(),
    )


def shared_delegate_registry(
    *,
    engine_factory: EngineFactory | None = None,
) -> DelegateSessionRegistry:
    """Process-wide DelegateSessionRegistry (inject factory for tests)."""
    global _registry
    with _lock:
        if engine_factory is not None:
            if _registry is not None:
                _registry.cancel_all()
            _registry = DelegateSessionRegistry(engine_factory=engine_factory)
            return _registry
        if _registry is None:
            _registry = DelegateSessionRegistry(
                engine_factory=production_engine_factory
            )
        return _registry


def reset_delegate_registry(
    *,
    engine_factory: EngineFactory | None = None,
) -> DelegateSessionRegistry:
    """Test/teardown helper — replace the process registry."""
    global _registry
    with _lock:
        if _registry is not None:
            _registry.cancel_all()
        _registry = DelegateSessionRegistry(
            engine_factory=engine_factory or production_engine_factory
        )
        return _registry


def _shutdown_children() -> None:
    with _lock:
        registry = _registry
    if registry is not None:
        registry.cancel_all()


atexit.register(_shutdown_children)
