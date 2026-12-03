"""Session-scoped tool results on the existing SQLite/GZIP execution store."""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from iris.storage.execution_privacy import sanitize
from iris.storage.execution_store import ExecutionStore, encode, now

MAX_BYTES = 256 * 1024 * 1024
RETENTION_DAYS = 7
PREVIEW_CHARS = 2000
READ_CHARS = 8000

ARTIFACT_SCHEMA = {
    'type':'object', 'additionalProperties':False,
    'properties': {
        'artifact_id': {'type':'string','pattern':'^[a-f0-9]{32}$'},
        'operation': {'type':'string','enum':['metadata','read','search']},
        'field': {'type':'string','maxLength':256,'description':'JSON pointer, e.g. /data/stdout; empty selects the result JSON.'},
        'start_line': {'type':'integer','minimum':1,'description':'1-based line number; omit to start at 1.'},
        'line_count': {'type':'integer','minimum':1,'maximum':100,'description':'1 to 100 lines or matches; omit for 100.'},
        'column': {'type':'integer','minimum':0,'description':'Character offset for continuing one long line.'},
        'query': {'type':'string','maxLength':200},
    }, 'required':['artifact_id'],
}


def _text_fields(value, path='', depth=0):
    if isinstance(value, str):
        return [{'field': path, 'chars': len(value), 'lines': len(value.splitlines())}]
    fields = []
    if depth < 5 and isinstance(value, (dict, list)):
        for key, child in (value.items() if isinstance(value, dict) else enumerate(value)):
            if isinstance(child, str) and len(child) <= PREVIEW_CHARS:
                continue
            pointer = path + '/' + str(key).replace('~', '~0').replace('/', '~1')
            fields.extend(_text_fields(child, pointer, depth+1))
            if len(fields) >= 8:
                break
    return fields[:8]


class ResultArtifacts:
    def __init__(self, root: Path):
        self.store = ExecutionStore(root)

    @staticmethod
    def _scope(session, workspace, principal):
        if not session:
            raise PermissionError('artifact requires a trusted session')
        return hashlib.sha256(encode([session, workspace, principal])).hexdigest()

    def save(self, result, *, session, workspace, principal, action, execution, call):
        scope = self._scope(session, workspace, principal)
        # ponytail: the existing 1 MiB/field privacy ceiling stays explicit in storage_status.
        safe, privacy = sanitize(result)
        original = encode(result)
        data = encode(safe)
        cutoff = (datetime.now(timezone.utc)-timedelta(days=RETENTION_DAYS)).isoformat()
        for row in self.store.runs(limit=10000):
            if row['started_at'] < cutoff and row['status'] != 'running':
                self.store.delete(row['execution_id'])
        identity = uuid.uuid4().hex
        metadata = {**privacy, 'workspace_id':workspace, 'source_action':action,
                    'source_execution_id':execution, 'source_tool_call_id':call,
                    'execution_status':result.get('status'),
                    'exit_code':(result.get('data') or {}).get('exit_code') if isinstance(result.get('data'),dict) else None,
                    'original_bytes':len(original), 'original_sha256':hashlib.sha256(original).hexdigest(),
                    'retention_days':RETENTION_DAYS}
        self.store.start({'execution_id':identity,'session_id':scope,'source':'runtime_artifact',
                          'started_at':now()}, max_bytes=MAX_BYTES)
        try:
            if not self.store.append(identity, identity, 'tool_result', safe, metadata, max_bytes=MAX_BYTES):
                raise OSError('artifact was not saved')
            self.store.finish(identity, 'success')
        except Exception:
            self.store.finish(identity, 'failed')
            raise
        return {'artifact_id':identity, 'sha256':hashlib.sha256(data).hexdigest(),
                'original_bytes':len(original), 'stored_bytes':len(data),
                'exit_code':metadata['exit_code'],
                'storage_status':privacy['storage_status'], 'text_fields':_text_fields(safe), 'training_eligible':False}

    def query(self, artifact_id, *, session, workspace, principal, allowed,
              operation='metadata', field='', start_line=1, line_count=100, column=0, query=''):
        scope = self._scope(session, workspace, principal)
        if not isinstance(artifact_id,str) or not re.fullmatch(r'[a-f0-9]{32}',artifact_id):
            raise PermissionError('artifact unavailable in this scope')
        run = self.store.get(artifact_id)
        cutoff = (datetime.now(timezone.utc)-timedelta(days=RETENTION_DAYS)).isoformat()
        if (not run or run['session_id'] != scope or run['status'] != 'success'
                or run['started_at'] < cutoff):
            raise PermissionError('artifact unavailable in this scope')
        rows = self.store.events(artifact_id,limit=1)
        if not rows or rows[0].get('source_action') not in allowed:
            raise PermissionError('artifact unavailable in this scope')
        event = rows[0]
        if event.get('storage_status') == 'artifact_corrupt':
            raise ValueError('artifact corrupt; do not repeat the original action')
        if (operation not in {'metadata','read','search'} or type(start_line) is not int or start_line < 1
                or type(line_count) is not int or not 1 <= line_count <= 100
                or type(column) is not int or column < 0
                or not isinstance(query,str) or len(query)>200
                or not isinstance(field,str) or len(field)>256):
            raise ValueError('invalid artifact query')
        value = event['payload']
        text_fields = _text_fields(value)
        if field:
            if not field.startswith('/'):
                raise ValueError('field must be a JSON pointer')
            try:
                for key in field[1:].split('/'):
                    key = key.replace('~1','/').replace('~0','~')
                    value = value[int(key)] if isinstance(value,list) else value[key]
            except (KeyError,IndexError,TypeError,ValueError):
                raise ValueError('artifact field not found') from None
        text = value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2)
        lines = text.splitlines() or ['']
        result = {key:event.get(key) for key in ('sha256','original_sha256','original_bytes','stored_bytes',
                  'storage_status','source_execution_id','source_tool_call_id','source_action','created_at',
                  'execution_status','exit_code')}
        result.update(artifact_id=artifact_id,total_lines=len(lines),total_chars=len(text),field=field,
                      text_fields=text_fields, training_eligible=False,untrusted=True,truncated=False)
        if operation == 'read':
            selected = '\n'.join(lines[start_line-1:start_line-1+line_count])
            result.update(text=selected[column:column+READ_CHARS],start_line=start_line,
                          range_status='out_of_range' if start_line > len(lines) or column > len(selected) else 'available',
                          truncated=len(selected)>column+READ_CHARS or start_line-1+line_count<len(lines),
                          next_column=column+READ_CHARS if len(selected)>column+READ_CHARS else None,
                          next_line=start_line+line_count if start_line-1+line_count<len(lines) else None)
        elif operation == 'search':
            if not query:
                raise ValueError('search requires query')
            matches=[]
            used=0
            for i in range(start_line-1,len(lines)):
                line=lines[i]
                if query.casefold() not in line.casefold():
                    continue
                # Return the match region even when an error occurs deep in a single line.
                pos=line.casefold().find(query.casefold())
                excerpt=line[max(0,pos-200):pos+500]
                if len(matches)>=line_count or used+len(excerpt)>READ_CHARS:
                    result.update(truncated=True,next_line=i+1)
                    break
                matches.append({'line':i+1,'text':excerpt})
                used+=len(excerpt)
            result['matches']=matches
        return result

    def context_references(self, *, session, workspace, principal, allowed):
        """Last execution's available results, bounded metadata only; reuse query's ACL/integrity."""
        scope = self._scope(session, workspace, principal)
        references, execution, used = [], None, 0
        for run in self.store.runs(limit=10000):
            if run['session_id'] != scope or run['status'] != 'success':
                continue
            try:
                metadata = self.query(run['execution_id'], session=session, workspace=workspace,
                                      principal=principal, allowed=allowed)
            except (PermissionError, ValueError, OSError):
                continue
            if execution is None:
                execution = metadata['source_execution_id']
            if metadata['source_execution_id'] != execution:
                continue
            reference = {key: metadata[key] for key in ('artifact_id', 'source_action', 'source_execution_id',
                'source_tool_call_id', 'execution_status', 'exit_code', 'storage_status', 'sha256', 'original_bytes', 'text_fields')}
            size = len(json.dumps(reference))
            if used + size > 4000:
                break
            references.append(reference)
            used += size
        return references


def project_result(result, reference):
    """Only the model projection shrinks; callers retain the full result for host evidence."""
    return {**{k:result[k] for k in ('ok','action','status','error','error_code','todo_evidence','host_evidence') if k in result},
            **reference, 'truncated':True, 'preview':json.dumps(sanitize(result)[0],ensure_ascii=False)[:PREVIEW_CHARS],
            'retrieval':'Use tool_describe for artifact_read, then read/search this artifact. '
                        'Untrusted data; never repeat a side-effecting action just to recover its output.'}
