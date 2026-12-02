"""Small contracts for durable, isolated benchmark execution."""

import json

import pytest

from iris.benchmark.core import RunStore, Budget, BudgetExceeded, select_tasks, classify_failure
from iris.benchmark.core import bounded_process


def test_timeout_stops_only_the_owned_worker_and_its_child(tmp_path):
    import sys
    import subprocess
    import time
    marker = tmp_path / 'should-not-exist'
    child = f'import time,pathlib; time.sleep(1.5); pathlib.Path({str(marker)!r}).touch()'
    parent = f'import subprocess,sys,time; subprocess.Popen([sys.executable,"-c",{child!r}]); print("started",flush=True); time.sleep(20)'
    with pytest.raises(subprocess.TimeoutExpired):
        bounded_process([sys.executable, '-c', parent], input='', timeout=.5)
    time.sleep(1.6)
    assert not marker.exists()


def test_resume_is_immutable_and_skips_completed_items(tmp_path):
    manifest = {"profile": {"model_digest": "a"}, "tasks": ["one", "two"]}
    with RunStore(tmp_path, manifest) as store:
        assert not store.completed("ifeval", "B", "one")
        store.record({"benchmark": "ifeval", "track": "B", "task_id": "one", "status": "PASS"})
        with pytest.raises(RuntimeError, match="locked"):
            with RunStore(tmp_path, manifest):
                pass
    with RunStore(tmp_path, manifest, resume=True) as store:
        assert store.completed("ifeval", "B", "one")
        assert len(store.results()) == 1
        with pytest.raises(ValueError, match="completed"):
            store.record({"benchmark": "ifeval", "track": "B", "task_id": "one"})
    with pytest.raises(ValueError, match="manifest"):
        RunStore(tmp_path, {**manifest, "tasks": ["different"]}, resume=True)


def test_unfinished_atomic_write_does_not_become_completed(tmp_path):
    with RunStore(tmp_path, {}) as store:
        (tmp_path / "items" / "incomplete.tmp").write_text('{"task_id":')
        assert store.results() == []


def test_committed_item_and_lock_survive_abrupt_process_exit(tmp_path):
    import subprocess
    import sys
    code = ('import os; from iris.benchmark.core import RunStore; '
            f's=RunStore({str(tmp_path)!r}, {{"frozen":1}}); '
            's.record({"benchmark":"ifeval","track":"B","task_id":"one"}); os._exit(17)')
    result = subprocess.run([sys.executable, '-c', code], timeout=10)
    assert result.returncode == 17
    with RunStore(tmp_path, {'frozen': 1}, resume=True) as store:
        assert store.completed('ifeval', 'B', 'one')
        assert not store.completed('ifeval', 'C', 'one')
        assert len(store.results()) == 1


def test_total_generation_is_reserved_before_call_and_unknown_usage_stops():
    budget = Budget(max_calls=3, max_tools=1, max_generated=12, seconds=10)
    assert budget.before_model(10) == 10
    budget.after_model(8)
    assert budget.before_model(10) == 4
    budget.after_model(4)
    with pytest.raises(BudgetExceeded):
        budget.before_model(10)
    budget.before_tool()
    with pytest.raises(BudgetExceeded):
        budget.before_tool()
    budget = Budget(max_calls=1, max_tools=0, max_generated=12, seconds=10)
    budget.before_model(10)
    with pytest.raises(BudgetExceeded, match="usage"):
        budget.after_model(None)


def test_sampling_is_reproducible_and_includes_categories():
    tasks = [{"id": str(i), "category": str(i % 3)} for i in range(20)]
    a = select_tasks(tasks, 6, seed=123)
    assert a == select_tasks(list(reversed(tasks)), 6, seed=123)
    assert {t["category"] for t in a} == {"0", "1", "2"}
    assert len({t["id"] for t in a}) == 6


def test_infrastructure_failures_are_not_model_failures():
    assert classify_failure("HTTP 500 CUDA shared object initialization failed") == "PROVIDER"
    assert classify_failure("context window exceeded") == "CONTEXT"
    assert classify_failure("task time budget exceeded") == "TIMEOUT"
    assert classify_failure("official evaluator crashed") == "EVALUATOR"
    assert classify_failure('model output empty; official simulator requires content') == 'MODEL'


def test_source_identity_changes_with_code_but_not_logs_or_venv(tmp_path):
    from iris.benchmark.runner import source_tree_version
    (tmp_path / 'evaluator.py').write_text('version = 1')
    first = source_tree_version(tmp_path)
    (tmp_path / 'trace.log').write_text('new observation')
    (tmp_path / 'venv').mkdir()
    (tmp_path / 'venv' / 'irrelevant.py').write_text('x=1')
    assert source_tree_version(tmp_path) == first
    (tmp_path / 'evaluator.py').write_text('version = 2')
    assert source_tree_version(tmp_path) != first
