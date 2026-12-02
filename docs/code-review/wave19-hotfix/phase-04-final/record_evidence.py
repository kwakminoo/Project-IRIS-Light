"""Record local identities and blocked acceptance; never invoke a model or alter prior runs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT))
from iris.benchmark.runner import code_version
from iris.benchmark.core import atomic_json


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    source = ROOT / 'integrations/iris-ide'
    installed = Path.home() / '.iris-light/runtimes/iris-ide'
    plugin_path = Path('plugins/vscode.typescript-language-features/extension/deps/typescript/lib/tsserver.js')
    identities = {}
    for label, base in (('source', source), ('installed', installed)):
        identities[label] = {str(rel): {'exists': (base / rel).is_file(),
            'sha256': sha(base / rel) if (base / rel).is_file() else None}
            for rel in (plugin_path, Path('lib/frontend/bundle.js'), Path('bridge/standalone-bridge.js'))}
    atomic_json(OUT / 'ide-installation-evidence.json', identities)
    cases = [
        ('react', '프론트앤드 프로그래밍/13. 리액트2.pdf', 71,
         'a3084dbf4c515470b0fc3a15f5e90cba522c950c57dd8733dc716262da825d78',
         '리엑트2실습 이라는 폴더를 만들어주고 이 자료에 있는 실습 코드를 모두 구현해줘.'),
        ('computer_vision', '컴퓨터비전/컴퓨터비전_08_백찬은.pdf', 45,
         '913bd1b7e1ba25c87458ceaf53e6db61b93b8bf414d2dc84fa2c1af6eb442801',
         '이 자료에 있는 실습 코드들을 각각 구현해줘.'),
    ]
    scenarios = []
    for name, relative, pages, expected, request in cases:
        pdf = Path.home() / 'Desktop/동양미래대학교 2학년 2학기' / relative
        actual = sha(pdf)
        assert actual == expected, (name, 'original PDF hash changed')
        scenarios.append({'id': name, 'source': str(pdf), 'sha256': actual,
            'original_hash_matches': True, 'prior_report_total_pages': pages,
            'request': request, 'status': 'NOT_RUN', 'attempts_this_phase': 0,
            'files': [], 'document_coverage': None, 'syntax': 'NOT_RUN',
            'imports_or_build': 'NOT_RUN', 'safe_execution': 'NOT_RUN',
            'reason': 'GPU_VALIDATION_PENDING; protected cold-load/runtime prerequisites unmet',
            'prior_phase04_failure_preserved': True})
    atomic_json(OUT / 'product-acceptance.json', {
        'PRODUCT_READY': False, 'BASELINE_READY': False, 'wave2_status': 'BLOCKED',
        'GPU_VALIDATION_PENDING': True, 'baseline_allowed': False,
        'independent_iris_model_training': 'Not blocked by these product gates; separate resource/pre-training-data policy applies.',
        'source_code_version': code_version(), 'model': 'gpt-oss:20b',
        'model_digest': 'f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe',
        'profile': {'context': 131072, 'kv_cache': 'q8_0', 'quantization': 'MXFP4',
                    'parallel': 1, 'reasoning_effort': 'high', 'cloud_fallback': False,
                    'product_max_generation_tokens': 16384},
        'actual_model_profile_this_phase': 'NOT_OBSERVED: target model unloaded',
        'isolated_real_app_ide_probe': 'PASS; handwritten smoke only, not PDF acceptance',
        'scenarios': scenarios})
    rows = []
    for path in sorted(OUT.rglob('*.xml')):
        suites = ET.parse(path).getroot().iter('testsuite')
        rows.append({'file': str(path.relative_to(OUT)), 'suites': [dict(s.attrib) for s in suites]})
    atomic_json(OUT / 'validation-index.json', {'reports': rows, 'counts_overlap': True})
    sources = [p for base in ('iris', 'vendor/iris-agent-core') for p in (ROOT / base).rglob('*.py')]
    snapshot = ROOT / '.tmp/iris-benchmark/phase04-final-source.zip'
    if not snapshot.exists():
        with zipfile.ZipFile(snapshot, 'x', zipfile.ZIP_DEFLATED) as archive:
            for path in sources:
                archive.write(path, path.relative_to(ROOT))
            archive.write(source / 'src/browser/iris-ide-frontend-contribution.ts',
                          'integrations/iris-ide/src/browser/iris-ide-frontend-contribution.ts')
    atomic_json(OUT / 'source-identity.json', {
        'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'code_version': code_version(), 'snapshot': str(snapshot.relative_to(ROOT)),
        'snapshot_sha256': sha(snapshot), 'source_hashes': {str(p.relative_to(ROOT)): sha(p) for p in sources}})
    print('Original PDF hashes, acceptance gates, IDE identities, source snapshot and JUnit index recorded.')


if __name__ == '__main__':
    main()
