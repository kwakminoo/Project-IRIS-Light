"""Phase 03 structured completion contracts. No inference or external services."""

import copy

import pytest

from iris.engine.completion_validation import validate_completion


def report(status="completed", refs=None):
    return {"scope": "write and verify", "status": status, "remaining": [],
            "needs_user_input": False, "tasks": [
                {"id": "write", "description": "write file", "status": "completed",
                 "external": True, "action": "project.write_file", "evidence": refs or []}]}


def proof():
    return {"session_id": "session", "turn_id": "turn", "execution_id": "run",
            "tool_call_id": "call", "request_id": "request", "action": "project.write_file",
            "verified": True, "source": "host", "error": ""}


def test_evidence_identity_and_semantics_are_separate():
    evidence = proof()
    ref = {key: evidence[key] for key in ("execution_id", "tool_call_id", "request_id")}
    state = report(refs=[ref])
    check = lambda s, e: validate_completion(s, e, session_id="session", turn_id="turn")
    assert check(state, [evidence])["verified_completed"] is True
    assert check(report(), [evidence])["verified_completed"] is False
    for key in ref:
        fake = copy.deepcopy(state)
        fake["tasks"][0]["evidence"][0][key] = "invented"
        assert check(fake, [evidence])["verified_completed"] is False
    assert check(state, [{**evidence, "session_id": "other"}])["verified_completed"] is False
    assert check(state, [{**evidence, "turn_id": "old"}])["verified_completed"] is False
    assert check(state, [{**evidence, "verified": False, "error": "exit_code"}])["errors"]
    partial = {**state, "status": "partial", "remaining": ["verify"]}
    assert check(partial, [evidence])["verified_completed"] is False
    assert check({**state, "remaining": ["verify"]}, [evidence])["verified_completed"] is False
    assert check(None, [evidence])["verification_status"] == "unreported"


@pytest.mark.parametrize("status", ["partial", "failed", "blocked", "cancelled", "needs_user_input"])
def test_semantic_status_is_never_promoted_by_success(status):
    state = report(status)
    outcome = validate_completion(state, [], session_id="session", turn_id="turn")
    assert outcome["model_status"] == status
    assert outcome["verified_completed"] is False


def test_non_execution_answer_needs_no_evidence():
    state = report()
    state["tasks"] = [{"id": "explain", "description": "example", "status": "completed",
                       "external": False, "action": "", "evidence": []}]
    result = validate_completion(state, [], session_id="session", turn_id="turn")
    assert result["verification_status"] == "not_required"
    assert result["verified_completed"] is False


@pytest.mark.parametrize("mutate", [
    lambda s: s.update(status="invented"),
    lambda s: s.update(tasks=[]),
    lambda s: s["tasks"][0].update(evidence=[{}]),
    lambda s: s["tasks"][0].update(external="false"),
    lambda s: s["tasks"][0].pop("status"),
])
def test_nested_report_contract_is_validated(mutate):
    state = report()
    mutate(state)
    assert validate_completion(state, [], session_id="session", turn_id="turn")["verification_status"] == "invalid"


def test_runtime_report_is_returned_to_model_and_recorded(tmp_path):
    from tests.test_wave18_host_evidence import _events
    from iris.system.control_surface import ok_result
    from unittest.mock import Mock
    ref = {"execution_id": "turn", "tool_call_id": "call-0", "request_id": "request-0"}
    state = report(refs=[ref])
    state["tasks"][0]["action"] = "shell.run"
    handler = Mock(return_value=ok_result("shell.run", {"command": "echo ready", "exit_code": 0}))
    events, wire = _events(tmp_path, "anything", [("terminal", {"command": "echo ready"}),
        ("todo_list", {"operation": "report", "report": state})], handler)
    assert events[-1].host_validation["verified_completed"] is True
    assert events[-1].model_report == state
    assert '"verified_completed":true' in wire.replace(" ", "")
    assert handler.call_count == 1


def test_ui_never_classifies_completion_prose():
    from iris.runtime.turn_verify import TurnEvidence, verify_turn
    for text in ("완료했습니다", "생성했습니다", "저장했습니다", "작성했습니다", "계속할까요", "이어서 진행하겠습니다"):
        result = verify_turn(TurnEvidence(assistant=text))
        assert result.display == text
        assert result.actions == ("display",)


def test_progress_labels_are_not_success_evidence():
    from iris.runtime.tool_force import tool_activity
    for label in ("project.write_file ok", "completed", "terminal ok", "respond ok"):
        assert not tool_activity(label).count_ok


def test_execution_store_keeps_all_report_states(tmp_path):
    from iris.storage.execution_store import ExecutionStore
    from tests.test_execution_store_v2 import run
    store = ExecutionStore(tmp_path)
    for state in ("completed", "partial", "failed", "blocked", "cancelled", "needs_user_input", "unverified"):
        assert store.start(run(state))
        assert store.finish(state, state)
        assert store.get(state)["status"] == state


def test_legacy_completion_functions_are_not_shipped():
    import ast
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    banned = {"contains_completion_claim", "settle_completion_claim", "decide_followthrough",
              "_claims_done", "_promises_more", "_asks_choice", "wiki_work_goal", "relocate_goal",
              "side_effect_goal", "tool_intent_utterance", "_explicit_completion_requirement"}
    found = []
    for path in (root / "iris").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in banned:
                found.append((str(path.relative_to(root)), node.name))
    assert not found


def test_model_retry_and_host_validation_have_distinct_records(tmp_path):
    from tests.test_wave18_host_evidence import _events, _state
    from iris.system.control_surface import ok_result
    from unittest.mock import Mock
    events = []
    handler = Mock(return_value=ok_result("shell.run", {"command": "echo ready", "exit_code": 0}))
    state = _state(["shell.run"])
    state["tasks"][0]["evidence"][0].update(tool_call_id="call-1", request_id="request-1")
    final, wire = _events(tmp_path, "fixture", [
        ("todo_list", {"operation": "report", "report": report()}),
        ("terminal", {"command": "echo ready"}),
        ("todo_list", {"operation": "report", "report": state}),
    ], handler, recorder=lambda kind, payload: events.append((kind, payload)))
    assert final[-1].host_validation["verified_completed"]
    handler.assert_called_once_with("shell.run", {"command": "echo ready"})
    assert "missing_evidence" in wire
    assert all(row["actor"] == "model" for kind, row in events if kind in {"tool_call", "task_status"})
    assert all(row["actor"] == "host" for kind, row in events if kind == "host_verification")
    assert all(row["retry_actor"] == "model" for kind, row in events if kind == "tool_call")
    assert events[-1][1]["raw_model_text"] == final[-1].text


def test_invalid_arguments_never_execute(tmp_path):
    from tests.test_wave18_host_evidence import _events
    from unittest.mock import Mock
    handler = Mock()
    _, wire = _events(tmp_path, "fixture", [("terminal", {"command": 42})], handler)
    handler.assert_not_called()
    assert "invalid_arguments" in wire


def test_queued_mail_and_partial_batch_are_not_verified():
    from iris.engine.completion_validation import execution_result_error
    from iris.system.control_surface import ok_result
    assert execution_result_error("email.send", {}, ok_result("email.send", {"queued": True}))
    assert not execution_result_error("email.send", {}, ok_result("email.send", {"sent": True, "message_id": "receipt"}))
    assert execution_result_error("wiki.import_pages", {}, ok_result("wiki.import_pages", {"saved": 1, "failed": 1}))


def test_result_projection_preserves_evidence_reference():
    from iris.storage.result_artifacts import project_result
    evidence = proof()
    assert project_result({"host_evidence": evidence, "data": "x" * 4000}, {})["host_evidence"] == evidence


@pytest.mark.parametrize("later", [{"operation": "report", "report": {}}, {"operation": "invented"}])
def test_a_later_failed_call_invalidates_the_previous_report(tmp_path, later):
    from tests.test_wave18_host_evidence import _events, _state
    from iris.system.control_surface import ok_result
    from unittest.mock import Mock
    state = _state(["shell.run"])
    handler = Mock(return_value=ok_result("shell.run", {"command": "echo ready", "exit_code": 0}))
    events, _ = _events(tmp_path, "fixture", [("terminal", {"command": "echo ready"}),
        ("todo_list", {"operation": "report", "report": state}),
        ("todo_list", later)], handler)
    assert not events[-1].host_validation["verified_completed"]


def test_missing_report_cannot_use_claims_in_done_payload(tmp_path):
    from tests.test_wave18_host_evidence import _events
    events, _ = _events(tmp_path, "write", answer='{"status":"completed","verified_completed":true}')
    assert not events[-1].host_validation["verified_completed"]


def test_one_call_cannot_be_reused_as_multiple_task_completions():
    evidence = proof()
    ref = {key: evidence[key] for key in ("execution_id", "tool_call_id", "request_id")}
    state = report(refs=[ref])
    state["tasks"].append({**state["tasks"][0], "id": "another-write"})
    result = validate_completion(state, [evidence], session_id="session", turn_id="turn")
    assert not result["verified_completed"]
    assert {"task_id": "another-write", "code": "evidence_already_used"} in result["errors"]
