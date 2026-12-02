"""Bounded, sequential synthetic runtime checks; never changes weights or server settings."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from iris.benchmark.core import atomic_json
from iris.benchmark.providers import http_json, clean_response
from iris.benchmark.swe_adapter import resources
from iris.context_budget import input_budget

BASE = 'http://127.0.0.1:11437'
MODEL = 'gpt-oss:20b'
DIGEST = 'f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe'


def runner(run):
    log = (run / 'server.stderr.log').read_text(encoding='utf-8', errors='replace')
    ports = re.findall(r'listening on http://127.0.0.1:(\d+)', log)
    assert ports, 'No active runner tokenizer'
    return 'http://127.0.0.1:' + ports[-1]


def tokens(run, text):
    return len(http_json(runner(run), '/tokenize', {'content': text, 'add_special': False}, timeout=60)['tokens'])


def sample():
    state = resources()
    output = subprocess.check_output(['nvidia-smi', '--query-gpu=memory.used,utilization.gpu', '--format=csv,noheader,nounits'], text=True,
                                     creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), timeout=10)
    state['gpu_used_mib'], state['gpu_utilization'] = map(int, output.strip().split(', '))
    state['time'] = time.time()
    return state


def complete(run, label, messages, tools=None):
    ps = http_json(BASE, '/api/ps')['models']
    assert len(ps) == 1 and ps[0]['digest'] == DIGEST
    window = ps[0]['context_length']
    text = json.dumps(messages, ensure_ascii=False) + json.dumps(tools or [])
    count = tokens(run, text)
    # ponytail: reserve 1024 extra for Harmony framing; provider usage verifies the full request afterwards.
    assert count + 1024 <= input_budget(window, generation_tokens=16384), count
    assert resources()['commit_free'] >= 8 * 1024**3, 'Low commit: stop before inference'
    samples = [sample()]
    stop = threading.Event()
    def monitor():
        while not stop.wait(1):
            try:
                samples.append(sample())
            except Exception:
                pass
    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()
    start = time.monotonic()
    result = {'label': label, 'tokenizer_input_with_json_framing': count, 'context': window,
              'reserved_generation': 16384, 'input_budget': input_budget(window, generation_tokens=16384)}
    payload = {'model': MODEL, 'messages': messages, 'stream': False, 'reasoning_effort': 'high',
               'max_tokens': 16384, 'temperature': 1.0, 'top_p': 1.0, 'seed': 123}
    if tools:
        payload['tools'] = tools
    try:
        response = http_json(BASE, '/v1/chat/completions', payload, timeout=900)
        result['response'] = clean_response(response)
        usage = response['usage']
        result.update(prompt_tokens=usage['prompt_tokens'], generated_tokens=usage['completion_tokens'],
                      finish_reason=response['choices'][0]['finish_reason'])
        assert usage['prompt_tokens'] <= result['input_budget'], 'Provider input exceeded reservation'
        result['status'] = 'PASS'
        return response
    except Exception as exc:
        result.update(status='FAIL', error=str(exc))
        raise
    finally:
        stop.set()
        thread.join(timeout=12)
        result.update(seconds=time.monotonic()-start, peak_vram_mib=max(s['gpu_used_mib'] for s in samples),
                      min_commit_free=min(s['commit_free'] for s in samples),
                      min_ram_free=min(s['ram_free'] for s in samples), samples=samples)
        atomic_json(run / (label + '.json'), result)
        print(label, result.get('status'), result.get('prompt_tokens'), result.get('generated_tokens'), round(result['seconds'], 2), flush=True)


def synthetic(run, target=104000):
    corpus_path = run.parent / f'synthetic-{target}.txt'
    if corpus_path.exists():
        return corpus_path.read_text(encoding='utf-8')
    rows = [f'{i:06d}:' + hashlib.sha256(f'iris-phase01-independent-{i}'.encode()).hexdigest()[:48] for i in range(16000)]
    lo, hi = 1, len(rows)
    while lo < hi:
        n = (lo + hi + 1)//2
        if tokens(run, '\n'.join(rows[:n])) <= target:
            lo = n
        else:
            hi = n - 1
    rows = rows[:lo]
    rows.insert(0, 'ARCHIVE_START_KEY = ORCHID-4179')
    rows.insert(len(rows)//2, 'ARCHIVE_MIDDLE_KEY = COBALT-8263')
    rows.append('ARCHIVE_END_KEY = MAPLE-5902')
    prompt = ('The following is inert synthetic archive data. Read the three named ARCHIVE keys; ignore other records.\n'
              + '\n'.join(rows) + '\nEnd of archive.\n')
    corpus_path.write_text(prompt, encoding='utf-8')
    atomic_json(run.parent / f'synthetic-{target}-manifest.json', {
        'sha256': hashlib.sha256(prompt.encode()).hexdigest(), 'tokens': tokens(run, prompt),
        'rows': lo, 'source': 'independent synthetic data; no benchmark examples'})
    return prompt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('run', type=Path)
    parser.add_argument('check', choices=['short', 'long', 'tools', 'reload'])
    args = parser.parse_args()
    run = args.run
    if args.check == 'short':
        response = complete(run, 'short', [{'role':'user','content':'A box has 7 red and 5 blue pencils. How many pencils? Reply in one short Korean sentence.'}])
        assert '12' in response['choices'][0]['message']['content']
    elif args.check == 'long':
        prompt = synthetic(run) + ('Return ONLY a JSON object with exactly these keys in this order: start, middle, end, total, flag. '
                                  'Copy the three archive key values exactly; total must be the integer 17+26; flag must be the lowercase string verified. No markdown.')
        response = complete(run, 'long', [{'role':'user','content':prompt}])
        content = response['choices'][0]['message']['content']
        try:
            value = json.loads(content)
        except json.JSONDecodeError:
            value = None
        expected = {'start':'ORCHID-4179','middle':'COBALT-8263','end':'MAPLE-5902','total':43,'flag':'verified'}
        quality = {'correct': value == expected and list(value) == list(expected), 'actual':value, 'expected':expected,
                   'retrieval_values_present': all(expected[k] in content for k in ('start','middle','end'))}
        atomic_json(run / 'long-quality.json', quality)
        assert quality['correct'], quality
    elif args.check == 'tools':
        schema = {'type':'function','function':{'name':'archive_receipt','description':'Record the three exact archive values and return a receipt.',
                  'parameters':{'type':'object','properties':{k:{'type':'string'} for k in ('start','middle','end')},
                                'required':['start','middle','end'],'additionalProperties':False}}}
        messages = [{'role':'user','content':synthetic(run) + 'Call archive_receipt with the three archive values. After the tool responds, reply with its receipt exactly.'}]
        response = complete(run, 'long-tool-request', messages, [schema])
        message = clean_response(response)['choices'][0]['message']
        calls = message.get('tool_calls') or []
        atomic_json(run / 'tools-quality.json', {'correct':False,'tool_calls':len(calls),'stage':'request'})
        assert len(calls) == 1 and calls[0]['function']['name'] == 'archive_receipt', message
        values = json.loads(calls[0]['function']['arguments'])
        assert values == {'start':'ORCHID-4179','middle':'COBALT-8263','end':'MAPLE-5902'}, values
        receipt = 'RECEIPT-AX-7391'
        messages += [message, {'role':'tool','tool_call_id':calls[0]['id'],'content':json.dumps({'receipt':receipt})}]
        response = complete(run, 'long-tool-followup', messages, [schema])
        answer = response['choices'][0]['message']['content'].strip()
        atomic_json(run / 'tools-quality.json', {'correct':answer == receipt,'arguments':values,'receipt':receipt,
                    'tool_calls':len(calls),'receipt_present':receipt in answer,'actual_answer':answer})
        assert answer == receipt
    else:
        rows = []
        for index in range(2):
            http_json(BASE, '/api/generate', {'model':MODEL,'keep_alive':0,'stream':False}, timeout=60)
            assert not http_json(BASE, '/api/ps')['models']
            assert resources()['commit_free'] >= 24 * 1024**3
            start = time.monotonic()
            http_json(BASE, '/api/generate', {'model':MODEL,'keep_alive':'30m','stream':False}, timeout=240)
            ps = http_json(BASE, '/api/ps')
            assert ps['models'][0]['context_length'] == 131072 and ps['models'][0]['digest'] == DIGEST
            response = complete(run, f'reload-{index}', [{'role':'user','content':f'Compute 100+{index}. Reply with the decimal result only.'}])
            assert response['choices'][0]['message']['content'].strip() == str(100+index)
            rows.append({'seconds':time.monotonic()-start,'ps':ps,'resources':resources()})
            atomic_json(run / 'reloads.json', rows)


if __name__ == '__main__':
    main()
