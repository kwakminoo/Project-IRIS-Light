"""One live continuation of replayable history, or the artifact follow-up scenario."""
import importlib.util
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('profile_probe', OUT.parent / 'phase-01/product_probe.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
p._fatal_log.close()
p._fatal_log = (OUT / 'product-faults.log').open('a', encoding='utf-8')
from iris.runtime.chat_context import active_messages, optimization_state
from iris.ui.widgets.context_ring import estimate_messages_tokens


def main():
    scenario = sys.argv[1] if len(sys.argv) > 1 else 'A'
    pdf_scenario = scenario.split('-', 1)[0]
    artifact = OUT / f'product-{scenario}.json'
    if artifact.exists():
        raise RuntimeError('Keep original evidence; use a new scenario label only after a defect fix')
    client = p.OllamaClient(p.GPT_OSS.endpoint, timeout_sec=2)
    was_loaded = client.loaded_context_length(p.GPT_OSS.model)
    resources = p.observe_resources(client.base_url)
    blockers = p.resource_blockers(resources, 'warm' if was_loaded else 'cold')
    result = dict(scenario=scenario, resources=resources, blockers=blockers, turns=[],
                  isolation='Temporary DB/Wiki/Core home; startup setup omitted; ordinary Qt dispatcher; replayed history explicitly synthetic')
    def save(stage):
        result['stage'] = stage
        artifact.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    if blockers:
        save('GPU_VALIDATION_PENDING')
        return
    app = p.QApplication(sys.argv)
    sandbox = Path(tempfile.mkdtemp(prefix='iris-context-product-'))
    result['sandbox'] = str(sandbox)
    db = p.Database(sandbox / 'iris.db')
    from iris.system import iris_ide_runtime as rt
    installed_ide = rt.runtime_install_dir()
    from iris.runtime import todo_host
    todo_store = todo_host.session_todo_store
    from iris.storage.user_profile import load_user_profile, save_user_profile
    profile = load_user_profile(db)
    profile.preferred_ide = 'iris_ide'
    save_user_profile(db, profile)
    p.save_selected_model(db, p.GPT_OSS.model)
    p.save_execution_settings(db, p.ExecutionHistorySettings(enabled=True))
    wiki = p.IrisWiki(docs_root=sandbox / 'docs', user_root=sandbox / 'wiki')
    home = sandbox / 'engine'
    home.mkdir()
    (home / 'config.yaml').write_text('agent:\n  tool_choice: auto\n', encoding='utf-8')
    engine = p.Engine(p.InternalSidecar(home=p.EngineHome(home)), staged_python=p.checkout_python(p.iris_agent_repo_dir()))
    with patch.object(p.mw, 'Database', return_value=db), patch.object(p.mw, 'IrisWiki', return_value=wiki), \
         patch.object(rt, 'iris_state_dir', return_value=sandbox), \
         patch.object(rt, 'runtime_install_dir', return_value=installed_ide), \
         patch.object(todo_host, 'session_todo_store', lambda sid, **kw: todo_store(sid, persist_dir=sandbox / 'todos')), \
         patch.object(p.mw.MainWindow, '_begin_startup_gate', lambda self: None), \
         patch('iris.ui.workers.iris_agent_workers.shared_engine', return_value=engine):
        save('constructing')
        win = p.mw.MainWindow(test_mode=False)
        from iris.ui.control_bindings import start_control_surface, mark_control_ready
        with patch.dict(os.environ, {'IRIS_CONTROL_ENABLED': '0'}):
            start_control_surface(win)
        mark_control_ready(win)
        win.show()
        workspace = None
        attachments = None
        try:
            win._settings.agent_enabled = True
            win._chat.set_models([p.OllamaModelInfo(name=p.GPT_OSS.model)])
            win._chat.select_model_silent(p.GPT_OSS.model)
            win._apply_selected_model(p.GPT_OSS.model, persist=True)
            save('model selected')
            p.until(lambda: win._hermes_model_worker is None, 240)
            result['selection'] = p.runtime_snapshot(client, p.GPT_OSS)
            assert result['selection']['status'] == 'VERIFIED', result['selection']
            if scenario.startswith('A'):
                for role, content in [
                    ('user', 'Build report.md in Korean. Never upload data; do not edit billing.csv. Use no external dependencies.'),
                    ('assistant', 'Decision: local files only. Verification partial: tests failed; fix before completion.\n```text\n' + 'diagnostic log retained in transcript\n' * 10000 + '```'),
                    ('user', 'Correction: the output is summary.md, not report.md. Keep all other constraints.'),
                    ('assistant', 'Pending: fix tests, then verify summary.md.')]:
                    assert win._chat_session.record(role, content) is None
                result['replay_before_tokens'] = estimate_messages_tokens(active_messages(db, win._conversation_id))
                requests = [('Continue our task by restating the current filename, language, all restrictions, '
                             'and unfinished verification. Do not run tools or claim completion. Answer in Korean.',
                             ('summary.md', 'billing.csv'))]
            elif scenario.startswith('B'):
                note = sandbox / 'source-log.txt'
                note.write_text('\n'.join(f'line {i}: ordinary diagnostic output' if i != 151 else
                                          'line 151: MARKER-K9' for i in range(1, 401)), encoding='utf-8')
                win._chat_session.attachments.attach([str(note)])
                win._chat_session.persist_attachments()
                requests = [(f'Use local_read_file once to read {note}. Keep the detailed output in its artifact. '
                             'Only report the read status; do not repeat the contents or call other tools yet.', ()),
                            ('Use artifact_read to retrieve lines 150 through 152 of the saved file content from the previous '
                             'result artifact. Do not read the original file again. Then execute the terminal command '
                             '`echo IRIS-B-42` and report the marker in line 151 and the command output.',
                             ('MARKER-K9', 'IRIS-B-42'))]
            elif pdf_scenario in {'react', 'computer_vision'}:
                source_report = json.loads((OUT.parents[1] / 'wave19-hotfix/phase-04-final/product-acceptance.json').read_text(encoding='utf-8'))
                source = next(row for row in source_report['scenarios'] if row['id'] == pdf_scenario)
                path = Path(source['source'])
                assert hashlib.sha256(path.read_bytes()).hexdigest() == source['sha256']
                result['original_scenario'] = source
                workspace = sandbox / 'workspace'
                workspace.mkdir()
                save('opening installed IDE')
                assert not win._open_ide_folder(str(workspace), source='chat')
                assert not win._wait_for_iris_ide_workspace(str(workspace))
                attachments = [str(path)]
                requests = [(source['request'], ())]
            else:
                raise ValueError('Scenario not implemented')
            for request, required in requests:
                previous = len(win._execution_history.list_runs())
                save('submitting')
                win._on_user_text(request, attachments=attachments)
                p.until(lambda: len(win._execution_history.list_runs()) > previous, 300 if attachments else 30)
                p.until(lambda: win._runs.running_count() == 0, 300)
                win._execution_history.flush()
                p.pause()
                run = win._execution_history.list_runs()[0]
                events = win._execution_history.events(run.get('id') or run.get('execution_id'))
                response = win._last_assistant_text
                result['turns'].append(dict(request=request, response=response, run=run, events=events,
                    observation=p.observed_runtime(p.GPT_OSS.endpoint, p.GPT_OSS.model, str(win._conversation_id))))
                result['optimization'] = optimization_state(db, win._conversation_id)
                save('response captured')
                assert run['status'] not in {'failed', 'cancelled'}, run['status']
                if scenario.startswith('B') and len(result['turns']) == 1:
                    assert any(e['type'] == 'tool_result' and e['payload'].get('ok')
                               and e['payload'].get('action') == 'local.read_file' for e in events), 'source read failed'
                assert all(word in response for word in required), response
            win._refresh_context_gauge()
            result['tooltip'] = win._chat._context_ring.toolTip()
            win.grab().save(str(OUT / f'product-{scenario}.png'))
            result['passed'] = True
        except Exception as exc:
            result['error'] = repr(exc)
            raise
        finally:
            if workspace is not None:
                result['files'] = [dict(path=str(path.relative_to(workspace)), bytes=path.stat().st_size,
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest()) for path in workspace.rglob('*') if path.is_file()]
                result['passed'] = False
                result['acceptance'] = 'PENDING_CONTENT_REVIEW'
            save('finished')
            win._on_chat_stop()
            win.close()
            p.until(lambda: not win.isVisible(), 60)
            engine.shutdown()
            if workspace is not None:
                rt.shared_iris_ide_runtime().stop()
            app.processEvents()
            if was_loaded is None:
                client._post_json('/api/generate', {'model': p.GPT_OSS.model, 'keep_alive': 0, 'stream': False})


if __name__ == '__main__':
    main()
