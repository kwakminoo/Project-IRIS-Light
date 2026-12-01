from unittest.mock import patch

from iris.ui.workers.backend_call import BackendRoute
from iris.ui.workers.routine_run_worker import RoutineRunWorker


def test_routine_worker_reports_actual_prepared_request_and_response():
    events = []
    worker = RoutineRunWorker(
        7, BackendRoute(backend="ollama", model="fixture"),
        prepare=lambda note: [{"role": "user", "content": "run fixture"}],
        on_event=lambda kind, payload: events.append((kind, payload)),
    )
    with patch("iris.ui.workers.routine_run_worker.collect_reply", return_value="finished fixture"):
        worker.run()
    assert [kind for kind, _ in events] == ["model_request", "model_response"]
    assert events[0][1]["messages"][0]["content"] == "run fixture"
    assert events[1][1]["text"] == "finished fixture"
