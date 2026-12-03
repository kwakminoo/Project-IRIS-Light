"""Two ordinary Qt chat submissions with isolated user data and the real local Provider."""
import json
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent
import faulthandler
import traceback
_fatal_log = (OUT / 'product-faults.log').open('a', encoding='utf-8')
faulthandler.enable(_fatal_log)
def exception_hook(kind, value, tb):
    traceback.print_exception(kind, value, tb, file=_fatal_log)
    _fatal_log.flush()
sys.excepthook = exception_hook
from iris.ui.qt_bootstrap import ensure_qt_webengine_ready
ensure_qt_webengine_ready()
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QEventLoop, QTimer
from iris.ui.window import main_window as mw
from iris.storage.database import Database
from iris.storage.model_prefs import save_selected_model
from iris.storage.execution_history import ExecutionHistorySettings, save_execution_settings
from iris.knowledge.iris_wiki import IrisWiki
from iris.infrastructure.ollama_client import OllamaModelInfo, OllamaClient
from iris.infrastructure.runtime_profile import GPT_OSS, observe_resources, resource_blockers, runtime_snapshot, observed_runtime
from iris.engine import Engine, EngineHome, InternalSidecar
from iris.engine._home import checkout_python
from iris.infrastructure.agent_runtime import iris_agent_repo_dir


def pause():
    loop = QEventLoop()
    QTimer.singleShot(100, loop.quit)
    loop.exec()


def until(predicate, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return
        pause()
    raise TimeoutError('Product condition timed out')


def main():
    client = OllamaClient(GPT_OSS.endpoint, timeout_sec=2)
    state = observe_resources(client.base_url)
    blockers = resource_blockers(state, 'warm' if client.loaded_context_length(GPT_OSS.model) else 'cold')
    result = {'preflight': state, 'blockers': blockers, 'turns': [], 'test_mode': False,
              'isolation': 'Temporary DB, Wiki and Core home; startup gate omitted; actual model selection and chat dispatcher unchanged'}
    artifact = OUT / 'product-live-final.json'
    if artifact.exists():
        raise RuntimeError('Preserve the first run; choose a new artifact after a confirmed fix')
    if blockers:
        artifact.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        return
    def checkpoint(stage):
        result['stage'] = stage
        artifact.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    checkpoint('preflight passed')
    app = QApplication(sys.argv)
    sandbox = Path(tempfile.mkdtemp(prefix='iris-profile-product-'))
    result['sandbox'] = str(sandbox)
    db = Database(sandbox / 'iris.db')
    save_selected_model(db, GPT_OSS.model)
    save_execution_settings(db, ExecutionHistorySettings(enabled=True))
    wiki = IrisWiki(docs_root=sandbox / 'docs', user_root=sandbox / 'wiki')
    home = sandbox / 'engine'
    home.mkdir()
    (home / 'config.yaml').write_text('agent:\n  tool_choice: auto\n', encoding='utf-8')
    engine = Engine(InternalSidecar(home=EngineHome(home)), staged_python=checkout_python(iris_agent_repo_dir()))
    note = sandbox / 'runtime-note.txt'
    note.write_text('IRIS-PROFILE-742', encoding='utf-8')
    with patch.object(mw, 'Database', return_value=db), patch.object(mw, 'IrisWiki', return_value=wiki), \
         patch.object(mw.MainWindow, '_begin_startup_gate', lambda self: None), \
         patch('iris.ui.workers.iris_agent_workers.shared_engine', return_value=engine):
        checkpoint('constructing MainWindow')
        win = mw.MainWindow(test_mode=False)
        checkpoint('MainWindow constructed')
        win.setWindowOpacity(1)
        win.show()
        try:
            win._settings.agent_enabled = True
            win._chat.set_models([OllamaModelInfo(name=GPT_OSS.model)])
            win._chat.select_model_silent(GPT_OSS.model)
            win._apply_selected_model(GPT_OSS.model, persist=True)
            checkpoint('model selected')
            until(lambda: win._hermes_model_worker is None, 240)
            result['selection'] = runtime_snapshot(client, GPT_OSS)
            checkpoint('selection completed')
            assert result['selection']['status'] == 'VERIFIED', result['selection']
            for request, expected in [('Reply exactly: READY', 'READY'),
                                      (f'local_read_file 도구로 {note} 파일을 읽은 다음 파일의 내용을 그대로 답해줘.', 'IRIS-PROFILE-742')]:
                previous = len(win._execution_history.list_runs())
                checkpoint('submitting: ' + request)
                win._on_user_text(request)
                until(lambda: len(win._execution_history.list_runs()) > previous, 20)
                until(lambda: win._runs.running_count() == 0, 240)
                pause()
                runs = win._execution_history.list_runs()
                run = runs[0]
                events = win._execution_history.events(run.get('id') or run.get('execution_id'))
                response = win._last_assistant_text
                row = {'request': request, 'response': response, 'expected': expected,
                       'run': run, 'events': events, 'runtime': runtime_snapshot(client, GPT_OSS),
                       'observation': observed_runtime(GPT_OSS.endpoint, GPT_OSS.model, str(win._conversation_id))}
                result['turns'].append(row)
                artifact.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
                assert expected in response, response
                assert row['runtime']['status'] == 'VERIFIED', row['runtime']
            win._refresh_context_gauge()
            result['tooltip'] = win._chat._context_ring.toolTip()
            win.grab().save(str(OUT / 'product-chat.png'))
            result['passed'] = True
        except Exception as exc:
            result['error'] = repr(exc)
            raise
        finally:
            artifact.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
            win._on_chat_stop()
            win.close()
            until(lambda: not win.isVisible(), 60)
            engine.shutdown()
            app.processEvents()


if __name__ == '__main__':
    main()
