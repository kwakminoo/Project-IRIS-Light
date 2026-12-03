import pytest
from unittest.mock import patch

from iris.engine import TurnFinished
from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
from iris.knowledge.iris_wiki import IrisWiki
from iris.storage.database import Database
from iris.storage.execution_history import ExecutionHistory, ExecutionHistorySettings, save_execution_settings
from iris.system.native_gateway import NativeGateway


@pytest.mark.parametrize("completion", ["success", "completed", "partial", "failed", "blocked", "cancelled", "needs_user_input", "unverified"])
def test_gateway_turn_records_actual_engine_event_and_terminal(tmp_path, completion):
    db = Database(tmp_path / "iris.db")
    wiki = IrisWiki(docs_root=tmp_path / "docs", user_root=tmp_path / "wiki")
    save_execution_settings(db, ExecutionHistorySettings(enabled=True))
    history = ExecutionHistory(db, wiki)
    recorder_results = []
    starts = []
    real_start = history.start

    def traced_start(*args, **kwargs):
        try:
            result = real_start(*args, **kwargs)
            starts.append(result)
            return result
        except Exception as exc:
            starts.append(repr(exc))
            raise

    history.start = traced_start

    class FixtureEngine:
        def bind_tool_handler(self, handler):
            pass

        def bind_execution_recorder(self, recorder):
            self.recorder = recorder

        def run_turn(self, turn):
            recorder_results.append(self.recorder("tool_call", {"action": "ping", "tool_call_id": "tool-1"}))
            yield TurnFinished("done", completion_status=completion)

        def shutdown(self):
            pass

    gateway = NativeGateway(lambda: IrisAgentInferenceTarget("fixture", "local"), db_path=tmp_path / "gateway.db", execution_history=history)
    try:
        with patch("iris.system.native_gateway.shared_engine") as shared:
            shared.return_value.fork.side_effect = FixtureEngine
            status, run = gateway._start({"message": "hello"}, "test-principal", allow_mcp=False)
            assert status == 202
            assert starts == [True]
            gateway._runs[run["run_id"]].thread.join(timeout=3)
            assert not gateway._runs[run["run_id"]].thread.is_alive()
            row = history.list_runs()[0]
            assert row["execution_id"] == run["run_id"]
            assert row["status"] == completion
            assert row["source"] == "gateway"
            assert recorder_results == [True]
            assert [event["type"] for event in history.events(run["run_id"])] == ["request", "tool_call", "final_response"]
    finally:
        gateway.close()
