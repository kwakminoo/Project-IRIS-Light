from iris.benchmark.datasets import model_input, supported_category, summarize
from iris.benchmark.bfcl_adapter import validate_execution
import pytest


def test_tool_metrics_detect_structured_domain_errors_without_changing_results():
    from iris.benchmark.core import tool_result_ok
    for value in ['Error during execution: bad arg', '  Traceback: failed',
                  '{"error":"unsupported path"}', {'error': 'not found'}, {'success': False}, {'ok': False}]:
        assert not tool_result_ok(value)
    for value in ['done', '{"error":null,"result":4}', {'errors': []}, ['error budget'], 0, None]:
        assert tool_result_ok(value)


def test_swe_grader_runs_offline_with_only_its_workspace_and_owned_cleanup(monkeypatch, tmp_path):
    import json
    import subprocess
    from iris.benchmark import swe_adapter
    calls = []
    def execute(command, **kwargs):
        calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0, json.dumps({'completed': True, 'resolved': False}), '')
    monkeypatch.setattr(swe_adapter, 'bounded_process', execute)
    monkeypatch.setattr(swe_adapter.subprocess, 'run', execute)
    request = {'run_id': 'test-run', 'track': 'C', 'profile': {'swe_evaluator_image': 'sha256:fixed'}}
    result = swe_adapter.grade_in_linux({'instance_id': 'case'}, {}, request, tmp_path, 'sha256:instance', 60)
    command, kwargs = calls[0]
    assert result == {'completed': True, 'resolved': False}
    assert command[:3] == ['docker', 'run', '--rm']
    assert command[command.index('--network') + 1] == 'none'
    assert '--pull=never' in command and 'sha256:fixed' in command
    assert json.loads(kwargs['input'])['expected_image_id'] == 'sha256:instance'
    assert calls[-1][0][:3] == ['docker', 'rm', '-f']
    assert calls[-1][0][-1].startswith('iris-evaluator-')
    assert len([a for a in command if a == '--mount']) == 2


def test_bfcl_execution_accepts_only_granted_calls_with_literal_arguments():
    validate_execution("lookup(key='x', values=[1, 2])", {"lookup"})
    for value in ("open('C:/secret')", "lookup(key=__import__('os').getcwd())",
                  "lookup(**{'key':'x'})", "lookup(key=(1).__class__)"):
        with pytest.raises(ValueError):
            validate_execution(value, {"lookup"})


def test_model_input_never_contains_answer_or_evaluator_fields():
    row = {"id": "x", "category": "simple_python", "prompt": "problem", "tools": [],
           "possible_answer": "SECRET", "patch": "SECRET", "test_patch": "SECRET",
           "evaluation_criteria": {"answer": "SECRET"}}
    assert "SECRET" not in str(model_input(row))
    assert set(model_input(row)) == {"prompt", "tools"}


def test_unimplemented_categories_are_not_reported_as_supported():
    assert supported_category("ifeval", "anything")
    assert supported_category("bfcl", "simple_python")
    assert not supported_category("bfcl", "web_search")


def test_scores_keep_infrastructure_failures_separate():
    rows = [
        {"benchmark": "ifeval", "track": "B", "status": "PASS", "score": {"prompt_strict": 1}},
        {"benchmark": "ifeval", "track": "B", "status": "FAIL", "failure_type": "MODEL", "score": {"prompt_strict": 0}},
        {"benchmark": "ifeval", "track": "B", "status": "BLOCKED", "failure_type": "PROVIDER", "score": None},
    ]
    result = summarize(rows)[0]
    assert result["scored"] == 2 and result["attempted"] == 3
    assert result["scores"]["prompt_strict"] == .5
    assert result["infrastructure_failures"] == 1


def test_non_scoring_bfcl_diagnostics_and_execution_limits_do_not_distort_accuracy():
    rows = [
        {'benchmark': 'bfcl', 'track': 'B', 'category': 'simple_python', 'score': {'accuracy': 1}},
        {'benchmark': 'bfcl', 'track': 'B', 'category': 'simple_python', 'score': {'accuracy': 0}},
        {'benchmark': 'bfcl', 'track': 'B', 'category': 'format_sensitivity', 'score': {'accuracy': 1}},
        {'benchmark': 'bfcl', 'track': 'B', 'category': 'memory_kv', 'score': None,
         'failure_type': 'BUDGET_EXCEEDED'},
    ]
    result = summarize(rows)[0]
    assert result['scores']['accuracy'] == .5
    assert result['scored'] == 2 and result['diagnostic_scored'] == 1
    assert result['infrastructure_failures'] == 0 and result['execution_limit_failures'] == 1


def test_instruction_accuracy_uses_instruction_count_instead_of_task_mean():
    rows = [{'benchmark': 'ifeval', 'track': 'B', 'score': {
        'instruction_strict_correct': 1, 'instruction_loose_correct': 1, 'instruction_count': n}}
        for n in (1, 9)]
    result = summarize(rows)[0]
    assert result['scores']['instruction_strict'] == .2
    assert result['instruction_count'] == 10
    assert 'instruction_count' not in result['scores']
