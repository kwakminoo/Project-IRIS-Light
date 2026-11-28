"""W18-07 Gateway/MCP/extension reliability contracts."""

from __future__ import annotations

import hashlib
import hmac
import json
import sys
from time import time
from types import SimpleNamespace
from unittest.mock import patch
from urllib.request import Request, urlopen

import pytest

from iris.engine import ContentDelta, TurnFinished
from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
from iris.mcp.native_manager import NativeMCPManager
from iris.system.control_surface import ControlSurface, MainThreadInvoker
from iris.system.native_gateway import NativeGateway


def _signed_event(secret: str, connector_id: str, payload: dict) -> dict[str, str]:
    stamp = int(time())
    nonce = "nonce-wave18-001"
    canonical = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    material = str(stamp).encode() + b"." + nonce.encode() + b"." + canonical
    signature = hmac.new(hashlib.sha256(secret.encode()).digest(), material, hashlib.sha256).hexdigest()
    return {"x-iris-connector": connector_id, "x-iris-timestamp": str(stamp),
            "x-iris-nonce": nonce, "x-iris-signature": signature}


def test_signed_webhook_can_retry_after_capacity_rejection(tmp_path):
    gateway = NativeGateway(lambda: IrisAgentInferenceTarget("local", "fixture"),
                            db_path=tmp_path / "gateway.db")
    try:
        connector = gateway._store.register_connector("fixture", ["support"])
        payload = {"event_id": "evt-capacity", "channel_id": "support", "actor_id": "actor",
                   "thread_id": "thread", "message": "hello"}
        path = f"/v1/agent/connectors/{connector['connector_id']}/events"
        headers = _signed_event(connector["secret"], connector["connector_id"], payload)
        gateway._start = lambda *_args, **_kwargs: (429, {"error": "gateway capacity reached"})
        assert gateway.webhook(path, payload, headers)[0] == 429
        gateway._start = lambda *_args, **_kwargs: (202, {"session_id": "session", "run_id": "run"})
        assert gateway.webhook(path, payload, headers)[0] == 202
        assert gateway._store.release_connector_event(
            connector["connector_id"], payload["event_id"], headers["x-iris-nonce"]
        ) is False
        assert gateway.webhook(path, payload, headers)[0] == 409
    finally:
        gateway.close()


def test_signed_webhook_keeps_reservation_if_failed_start_created_run(tmp_path):
    gateway = NativeGateway(lambda: IrisAgentInferenceTarget("local", "fixture"),
                            db_path=tmp_path / "gateway.db")
    try:
        connector = gateway._store.register_connector("fixture", ["support"])
        payload = {"event_id": "evt-started", "channel_id": "support", "actor_id": "actor",
                   "thread_id": "thread", "message": "hello"}
        path = f"/v1/agent/connectors/{connector['connector_id']}/events"
        headers = _signed_event(connector["secret"], connector["connector_id"], payload)

        def failed_after_run(*_args, **_kwargs):
            gateway._runs["failed-run"] = SimpleNamespace(status="failed")
            return 503, {"error": "could not start agent run"}

        gateway._start = failed_after_run
        assert gateway.webhook(path, payload, headers)[0] == 503
        gateway._start = lambda *_args, **_kwargs: (202, {"session_id": "second", "run_id": "second"})
        assert gateway.webhook(path, payload, headers)[0] == 409
    finally:
        gateway.close()


def test_gateway_sse_stream_and_last_event_id_preserve_ndjson(tmp_path):
    class FixtureEngine:
        def bind_tool_handler(self, _handler):
            pass

        def run_turn(self, _turn):
            yield ContentDelta("part")
            yield TurnFinished("whole")

        def shutdown(self):
            pass

    gateway = NativeGateway(lambda: IrisAgentInferenceTarget("local", "fixture"),
                            db_path=tmp_path / "gateway.db")
    surface = ControlSurface(invoker=MainThreadInvoker(), port=0, token="control", gateway=gateway)
    with (patch("iris.system.native_gateway.shared_engine") as shared,
          patch("iris.system.control_surface.write_control_endpoint"),
          patch("iris.system.control_surface.clear_control_endpoint")):
        shared.return_value.fork.side_effect = FixtureEngine
        surface.start()
        surface.booting = False
        try:
            base = f"http://127.0.0.1:{surface.bound_port}/v1/agent"
            with urlopen(Request(base + "/runs", data=b'{"message":"hi"}', method="POST",
                                 headers={"Authorization": "Bearer control",
                                          "Content-Type": "application/json"}), timeout=10) as response:
                opened = json.load(response)
            url = base + "/runs/" + opened["run_id"] + "/events"
            with urlopen(Request(url, headers={"Authorization": "Bearer control"}), timeout=10) as response:
                assert response.headers.get_content_type() == "application/x-ndjson"
                rows = [json.loads(line) for line in response.read().splitlines()]
                assert [row["type"] for row in rows] == ["delta", "finished"]
            with urlopen(Request(url, headers={"Authorization": "Bearer control",
                                                "Accept": "text/event-stream"}), timeout=10) as response:
                assert response.headers.get_content_type() == "text/event-stream"
                body = response.read().decode()
                assert "id: 1\nevent: delta\ndata: " in body
                assert "id: 2\nevent: finished\ndata: " in body
            with urlopen(Request(url, headers={"Authorization": "Bearer control",
                                                "Accept": "text/event-stream",
                                                "Last-Event-ID": "1"}), timeout=10) as response:
                replay = response.read().decode()
                assert "event: delta" not in replay
                assert "id: 2\nevent: finished\ndata: " in replay
            capabilities = gateway.get("/v1/agent/capabilities")[1]
            assert capabilities["events"] == "ndjson"
            assert capabilities["event_streams"] == ["ndjson", "sse"]
        finally:
            surface.stop()


def test_mcp_config_lifecycle_invalidates_model_bindings(tmp_path, monkeypatch):
    manager = NativeMCPManager(home=tmp_path)
    monkeypatch.setattr(manager, "discover", lambda *_args, **_kwargs: {
        "status": "connected", "tools": [{"name": "read", "inputSchema": {"type": "object"}}],
    })
    manager.register("fixture", {"command": sys.executable, "args": ["-V"],
                                 "enabled": True, "model_enabled": True})
    original = manager.model_bindings(lambda: False)
    assert len(original) == 1
    manager.update("fixture", {"command": sys.executable, "args": ["-u", "-V"],
                               "enabled": True, "model_enabled": True})
    updated = manager.model_bindings(lambda: False)
    assert len(updated) == 1
    assert updated[0].config_fingerprint != original[0].config_fingerprint
    assert manager._binding_status("fixture", original[0].config_fingerprint, gateway=False) == "config_changed"
    manager.set_enabled("fixture", False)
    assert manager.model_bindings(lambda: False) == ()
    manager.set_enabled("fixture", True)
    assert len(manager.model_bindings(lambda: False)) == 1
    manager.remove("fixture")
    assert manager.catalog() == []
    assert manager._binding_status("fixture", updated[0].config_fingerprint, gateway=False) == "not_registered"


def test_mcp_dialog_can_update_disable_enable_and_remove(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication, QMessageBox, QPushButton
    from iris.ui.chat import skill_mcp_dialogs as dialogs

    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(dialogs, "iris_agent_root", lambda: tmp_path)
    monkeypatch.setattr(dialogs, "probe_mcp_ok", lambda _name: True)
    monkeypatch.setattr(dialogs, "_sync_wiki_catalog", lambda: None)
    monkeypatch.setattr(QMessageBox, "information", lambda *_args: None)
    monkeypatch.setattr(QMessageBox, "question", lambda *_args: QMessageBox.StandardButton.Yes)
    dialog = dialogs.McpDialog()

    def current_button(name: str):
        card = next(dialog._list_lay.itemAt(i).widget() for i in range(dialog._list_lay.count())
                    if isinstance(dialog._list_lay.itemAt(i).widget(), dialogs._ItemCard))
        return card.findChild(QPushButton, name)

    try:
        dialog._name_edit.setText("fixture")
        dialog._cmd_edit.setText(sys.executable)
        dialog._args_edit.setText("-V")
        next(button for button in dialog.findChildren(QPushButton) if button.text() == "추가").click()
        manager = NativeMCPManager(home=tmp_path)
        assert manager.catalog()[0]["status"] == "configured"
        from iris.system.iris_agent_control_sync import edit_mcp_servers

        with edit_mcp_servers(tmp_path) as servers:
            servers["fixture"]["timeout"] = 37
        dialog._name_edit.setText("fixture")
        dialog._cmd_edit.setText(sys.executable)
        dialog._args_edit.setText("-u -V")
        dialog.findChild(QPushButton, "McpUpdateBtn").click()
        assert manager._servers()["fixture"]["args"] == ["-u", "-V"]
        assert manager._servers()["fixture"]["timeout"] == 37
        current_button("McpToggleBtn").click()
        app.processEvents()
        assert manager.catalog()[0]["status"] == "disabled"
        assert not current_button("SkillMcpUseBtn").isEnabled()
        current_button("McpToggleBtn").click()
        app.processEvents()
        assert manager.catalog()[0]["status"] == "configured"
        current_button("McpRemoveBtn").click()
        assert manager.catalog() == []
    finally:
        dialog.close()


def test_gateway_mcp_dispatch_receives_gateway_surface(tmp_path, monkeypatch):
    from iris.engine import runtime
    from iris.engine.types import CancelToken, ChatTranscript, EngineHome, EngineReady, InternalSidecar, StatelessTurn
    from iris.mcp.native_manager import NativeMCPManager
    from iris.system.execution_context import ExecutionContext

    source = InternalSidecar(EngineHome(tmp_path))
    engine = runtime.Engine(source)
    engine.bind_tool_handler(lambda action, args: {"ok": True, "action": action})
    engine.bind_mcp_approval(lambda _spec, _args: True)
    engine.ensure_ready = lambda: EngineReady(source, "ready")
    engine._child = type("Child", (), {"pid": 1, "poll": lambda _: None})()
    engine._write_turn = lambda *_args, **_kwargs: None
    seen = []

    def read_events(*_args, **kwargs):
        seen.append(kwargs["execution_context"])
        return iter([TurnFinished("done")])

    engine._read_turn_events = read_events
    monkeypatch.setattr(runtime, "_bind_terminal_udp",
                        lambda: (type("Sock", (), {"close": lambda _: None})(), 12345))
    monkeypatch.setattr(NativeMCPManager, "model_bindings", lambda *_args, **_kwargs: ())
    context = ExecutionContext(session_id="gateway-session", source="gateway", principal="client",
                               permission_scope="gateway.mcp")
    turn = StatelessTurn(ChatTranscript.parse([{"role": "user", "content": "test"}]),
                         IrisAgentInferenceTarget("local", "fixture"), CancelToken(),
                         speak_surface="gateway", execution_context=context)
    assert list(engine.run_turn(turn)) == [TurnFinished("done")]
    assert seen[0].surface == "gateway"
    assert seen[0].permission_scope == "gateway.mcp"


def test_managed_mobile_mcp_cannot_claim_removal(tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication, QMessageBox, QPushButton
    from iris.system.iris_agent_control_sync import ensure_mcp_in_config
    from iris.ui.chat import skill_mcp_dialogs as dialogs

    assert ensure_mcp_in_config(home=tmp_path)[0]
    manager = NativeMCPManager(home=tmp_path)
    assert "mobile-mcp" in {row["name"] for row in manager.catalog()}
    from iris.system.iris_agent_control_sync import edit_mcp_servers

    with edit_mcp_servers(tmp_path) as servers:
        del servers["mobile-mcp"]
    assert ensure_mcp_in_config(home=tmp_path)[1] is True
    assert "mobile-mcp" in {row["name"] for row in manager.catalog()}
    with pytest.raises(ValueError, match="managed|관리"):
        manager.remove("mobile-mcp")
    assert ensure_mcp_in_config(home=tmp_path)[1] is False

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(dialogs, "iris_agent_root", lambda: tmp_path)
    monkeypatch.setattr(dialogs, "probe_mcp_ok", lambda _name: False)
    monkeypatch.setattr(dialogs, "_sync_wiki_catalog", lambda: None)
    notices = []
    monkeypatch.setattr(QMessageBox, "question", lambda *_args: QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(QMessageBox, "warning", lambda *_args: notices.append(True))
    dialog = dialogs.McpDialog()
    try:
        card = next(dialog._list_lay.itemAt(i).widget() for i in range(dialog._list_lay.count())
                    if isinstance(dialog._list_lay.itemAt(i).widget(), dialogs._ItemCard)
                    and dialog._list_lay.itemAt(i).widget()._name == "mobile-mcp")
        assert not card.findChild(QPushButton, "McpRemoveBtn").isEnabled()
        dialog._on_remove("mobile-mcp")
        assert notices
        assert "mobile-mcp" in {row["name"] for row in manager.catalog()}
    finally:
        dialog.close()
