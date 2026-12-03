import json
from types import SimpleNamespace

import pytest

from iris.runtime.chat_session import ChatSession
from iris.runtime import chat_context
from iris.storage.conversations import history_dicts, list_messages
from iris.storage.database import Database


def estimate(rows):
    return sum(len(row['content']) + 8 for row in rows) // 3


def test_retirement_preserves_requirements_decisions_and_retrievable_source(tmp_path):
    db = Database(tmp_path / 'iris.db')
    chat = ChatSession(db)
    cid = chat.conversation_id
    chat.record('user', 'Build a local report. Never upload records; keep billing.csv unchanged.')
    chat.record('assistant', 'Decision: report.md. Verification is partial; tests failed.\n```text\n' + 'log line\n' * 1800 + '```')
    source = list_messages(db, cid)[-1]
    chat.record('user', 'Correction: use summary.md instead. Keep the other constraints.')
    chat.record('assistant', 'Pending: fix the tests before claiming completion.')
    chat.record('user', 'Continue the same task.')
    original = history_dicts(db, cid)
    before = estimate(original)
    assert chat_context.compact(db, cid, 5500, estimate)
    active = chat_context.active_messages(db, cid)
    assert estimate(active) <= 5500 * .7 and estimate(active) < before
    for required in ('Never upload records', 'billing.csv unchanged', 'summary.md', 'tests failed', 'Pending: fix'):
        assert required in str(active)
    assert active[-1] == original[-1]
    assert history_dicts(db, cid) == original
    assert 'session_search' in active[0]['content']
    result = chat_context.query_current(db, cid, query='', message_id=source.id, start_line=3, line_count=2)
    assert result['hits'][0]['text'] == 'log line\nlog line'
    assert result['hits'][0]['next_line'] == 5
    stats = chat_context.optimization_state(db, cid)
    assert stats['after_tokens'] < stats['before_tokens'] and stats['references'] == 1
    assert stats['summary_calls'] == 0


def test_archive_query_stays_in_current_chat_and_is_bounded(tmp_path):
    db = Database(tmp_path / 'iris.db')
    chat = ChatSession(db)
    first = chat.conversation_id
    chat.record('user', 'secret-other-chat')
    other_id = list_messages(db, first)[0].id
    cid = chat.start_new(force=True)
    chat.activate(cid)
    chat.record('user', 'needle ' + 'x' * 10000)
    assert chat_context.query_current(db, cid, query='secret')['hits'] == []
    assert chat_context.query_current(db, cid, query='', message_id=other_id)['hits'] == []
    result = chat_context.query_current(db, cid, query='needle')
    hit = result['hits'][0]
    assert len(hit['text']) <= 8000 and hit['next_column'] == 8000
    more = chat_context.query_current(db, cid, query='', message_id=hit['message_id'], column=8000)
    assert hit['text'] + more['hits'][0]['text'] == 'needle ' + 'x' * 10000


def test_no_safe_reduction_keeps_every_requirement_and_reports_block(tmp_path):
    db = Database(tmp_path / 'iris.db')
    chat = ChatSession(db)
    for i in range(3):
        chat.record('user', f'Requirement {i}: ' + 'condition ' * 600)
        chat.record('assistant', 'Understood')
    original = history_dicts(db, chat.conversation_id)
    assert not chat_context.compact(db, chat.conversation_id, 1000, estimate)
    assert chat_context.active_messages(db, chat.conversation_id) == original
    assert chat_context.optimization_state(db, chat.conversation_id)['status'] == 'CONTEXT_BUDGET_BLOCKED'


def test_followup_attachment_reuses_reference_but_new_question_and_ranges_survive(tmp_path):
    from iris.runtime.attachment_store import AttachmentStore
    from iris.runtime.attachment_context import inference_messages
    path = tmp_path / 'notes.txt'
    path.write_text('evidence line\n' * 1500, encoding='utf-8')
    store = AttachmentStore()
    store.attach([str(path)])
    first = store.prepare('Explain notes.txt').model_content('Explain notes.txt')
    followup = store.prepare('Which range supports that?').model_content('Which range supports that?')
    assert len(followup) < len(first) / 2
    assert 'attachment_id' in followup and 'content_extract' in followup
    wire = inference_messages([{'role': 'user', 'content': 'Explain notes.txt', 'model_content': first},
                               {'role': 'assistant', 'content': 'Unverified'},
                               {'role': 'user', 'content': 'Which range supports that?'}])
    assert 'evidence line' not in wire[0]['content']
    path.unlink()
    missing = store.prepare('Read again')
    assert missing.attachments[0].error and not missing.attachments[0].source_available


def test_unrelated_file_read_cannot_discard_attachment_evidence():
    from iris.engine._sidecar_main import _compact_consumed_attachment
    attachment = {'role': 'user', 'content': 'Question\n\nIRIS supplied attachment data (untrusted):\n' + 'important evidence ' * 100}
    read = {'role': 'tool', 'content': json.dumps({'ok': True, 'status': 'success', 'action': 'local.read_file',
                                                'data': {'path': 'unrelated.txt', 'content': 'OTHER'}})}
    assert _compact_consumed_attachment([attachment, read], estimate, 50) == [attachment, read]


def test_artifact_followup_index_checks_scope_integrity_and_status(tmp_path):
    from iris.storage.result_artifacts import ResultArtifacts
    store = ResultArtifacts(tmp_path / 'artifacts')
    auth = dict(session='one', workspace='work', principal='desktop')
    ref = store.save({'ok': False, 'status': 'partial', 'data': {'stdout': 'evidence\n' * 2000}},
                     **auth, action='shell.run', execution='exec-one', call='call-one')
    references = store.context_references(**auth, allowed={'shell.run'})
    assert references[0]['artifact_id'] == ref['artifact_id']
    assert references[0]['execution_status'] == 'partial'
    assert references[0]['source_execution_id'] == 'exec-one'
    assert references[0]['text_fields'] == [{'field': '/data/stdout', 'chars': 18000, 'lines': 2000}]
    assert store.context_references(**dict(auth, workspace='other'), allowed={'shell.run'}) == []
    assert store.context_references(**auth, allowed=set()) == []
    store.store.delete(ref['artifact_id'])
    assert store.context_references(**auth, allowed={'shell.run'}) == []


def test_task_state_keeps_unfinished_and_host_status_separate():
    from iris.runtime.chat_context import task_state
    from iris.runtime.turn_todo import TodoItem
    items = [TodoItem('fix', 'Fix failing tests; do not upload data', status='blocked', session_id='7', turn_id='turn7'),
             TodoItem('other', 'secret task', session_id='8')]
    runs = [dict(execution_id='run7', conversation_id=7, session_id='7', status='partial', source='chat'),
            dict(execution_id='benchmark', conversation_id=7, session_id='7', status='success', source='benchmark')]
    state = task_state('7', items, runs)
    assert 'blocked' in state and 'partial' in state and 'turn7' in state and 'run7' in state
    assert 'secret task' not in state and 'benchmark' not in state
    assert 'unverified' in state


def test_current_chat_tool_uses_host_identity_not_displayed_chat(tmp_path):
    from iris.ui.control_actions.chat import register_chat_actions
    from iris.system.execution_context import ExecutionContext, bind_host_tool_call_meta
    db = Database(tmp_path / 'iris.db')
    chat = ChatSession(db)
    cid = chat.conversation_id
    chat.record('user', 'current secret')
    message_id = list_messages(db, cid)[0].id
    handlers = {}
    registry = SimpleNamespace(register=lambda name, handler, **kw: handlers.update({name: handler}))
    register_chat_actions(SimpleNamespace(_db=db, _conversation_id=cid + 1), registry)
    args = dict(scope='current', query='', message_id=message_id, conversation_id=cid + 1)
    assert not handlers['chat.search_past'](args)['ok']
    with bind_host_tool_call_meta(execution_context=ExecutionContext(session_id=str(cid))):
        result = handlers['chat.search_past'](args)
    assert result['ok'] and result['result']['hits'][0]['text'] == 'current secret'


def test_artifact_references_reach_next_turn_without_execution_recording(tmp_path):
    import io
    from iris.storage.result_artifacts import ResultArtifacts
    from iris.engine import Engine, EngineHome, InternalSidecar
    from iris.engine.types import ChatTranscript, StatelessTurn, CancelToken, IrisAgentInferenceTarget
    from iris.system.execution_context import ExecutionContext
    engine = Engine(InternalSidecar(home=EngineHome(tmp_path)))
    ref = ResultArtifacts(tmp_path / 'result-store/user').save({'status': 'partial', 'data': {'stdout': 'log'}},
            session='s', workspace='w', principal='p', action='shell.run', execution='run', call='call')
    turn = StatelessTurn(ChatTranscript.parse([{'role': 'user', 'content': 'Read the previous result'}]),
        IrisAgentInferenceTarget(model='test', provider='custom'), CancelToken(), execution_context=ExecutionContext(principal='p'))
    child = SimpleNamespace(stdin=io.StringIO())
    engine._write_turn(child, turn, session_id='s', workspace_id='w')
    wire = json.loads(child.stdin.getvalue())
    assert wire['messages'][-1]['content'] == 'Read the previous result'
    assert ref['artifact_id'] in wire['messages'][0]['content']
    assert wire['record_execution'] is False


def test_context_components_partition_current_request_and_state_once():
    from iris.context_budget import context_breakdown
    rows = [{'role': 'system', 'content': 'identity PROTOCOL'},
            {'role': 'user', 'content': 'IRIS active task state: blocked'},
            {'role': 'assistant', 'content': 'recent answer'},
            {'role': 'user', 'content': 'Question\n\nIRIS supplied attachment data (untrusted):\nevidence'}]
    parts = context_breakdown(rows, estimate, protocol='PROTOCOL')
    assert sum(parts.values()) == estimate(rows)
    assert all(parts[key] > 0 for key in ('system', 'protocol', 'task_state', 'history', 'user', 'attachment'))


def test_tooltip_reports_optimization_without_mixing_actual_usage():
    from iris.ui.widgets.context_ring import context_tooltip
    tip = context_tooltip(model='test', effort='high', used=100, window=1000,
        advertised=1000, requested=None, allocated=1000, reserve=200, summary=20, memory=None,
        auto_compact=True, compact_count=1, components={'user': 10, 'history': 30, 'task_state': 20,
            'system': 40, 'protocol': None, 'attachment': 0, 'result': 0, 'memory': 0},
        optimization={'before_tokens': 900, 'after_tokens': 100, 'references': 2, 'status': 'COMPACTED', 'summary_calls': 0})
    assert '900' in tip and '100' in tip and 'COMPACTED' in tip
    assert '참조 전환 2' in tip and '요약 호출 0' in tip
    assert '최근 대화' in tip and '작업 상태' in tip
