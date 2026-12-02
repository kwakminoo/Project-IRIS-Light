# Reproduction & Resume Guide

이 작업은 Windows PowerShell에서 실행했다. 제품 환경은 `.venv`, 공식 evaluator는 `.tmp/iris-benchmark/venv`의 Python 3.12, Agent는 설치된 IRIS Core venv를 사용한다. 원본 데이터·전체 결과·도구 출력은 `.tmp/iris-benchmark`에 보존된다. 이 폴더는 Git 대상이 아니므로 다른 PC로 이전하려면 별도로 보관해야 한다.

## 현재 workspace에서 실행

```powershell
Set-Location 'C:\Users\kwakm\Desktop\Cusor-Project\Project-IRIS-Light-main'
Invoke-RestMethod http://127.0.0.1:11435/api/version
Invoke-RestMethod http://127.0.0.1:11435/api/ps
.venv\Scripts\python.exe -m iris.benchmark.runner --help
```

진단 서버 11435가 실행 중이고, `/api/ps`가 정확히 한 개의 고정 digest 모델과 context 32768을 보고해야 한다. 모델이 만료됐으면 동일 서버에 명시적인 native preload를 사용할 수 있다. 다른 추론이 실행 중일 때 모델을 unload/reload하지 않는다.

```powershell
$body = '{"model":"gpt-oss:20b","stream":false,"keep_alive":"30m","options":{"num_ctx":32768}}'
Invoke-RestMethod http://127.0.0.1:11435/api/generate -Method Post -ContentType 'application/json' -Body $body
```

이 preload는 서버의 max-loaded 설정이나 default keep-alive를 변경하지 않는다. 11435가 없거나 CUDA 재로딩이 다시 실패하면 runtime 복구부터 필요하다. 기존 사용자 서버 종료 또는 자동 승인 거부 우회 명령을 실행하지 않는다.

현재 **PILOT_READY=BLOCKED**이므로 아래 명령을 즉시 실행하지 않는다. 반복된 Ollama tool-call parser 500의 복구를 합성 도구 상호작용으로 검증해야 한다. 짧은 READY 응답만으로 충분하지 않다. 코드·패키지·서버 버전·프로필을 바꾸지 않고 문제가 복구된 경우에만 같은 run을 이어갈 수 있다. 초기 평가의 조건부 재개 명령은 다음과 같다.

```powershell
.venv\Scripts\python.exe -m iris.benchmark.runner --run-id wave19-initial-01 --stage initial --profile docs/code-review/wave19/pilot-profile.json --allow-pilot --time-budget 18000 --resume
```

최초 실행에서만 `--resume`을 뺀다. `--benchmarks ifeval bfcl tau2 swebench`, `--tracks B C`, `--task-ids ...`로 범위를 좁힐 수 있다. task ID는 **사전 생성된 해당 단계 plan 안의 ID**여야 한다. 동일 run에서 범위를 넓혀 재개하면 완료된 PASS/FAIL/BLOCKED 문제를 모두 건너뛴다. 현재 3개 완료, 197개 미실행, 누적 실행 134.21초다. `--time-budget`은 누적 초 단위이며 이전 소요 시간과 중단 중이던 문제의 시간을 포함한다. 전체 작업의 7시간 상한은 문서·준비 시간도 포함하므로 별도로 관리한다. 이번 작업은 약 02:58 KST에 시작했으며 09:58 KST를 넘기지 않는 조건이었다.

데이터 hash, 코드 hash, 설치 Core hash, 평가 패키지 버전, 프로필이 바뀌면 같은 run ID의 재개를 거부한다. 점수를 높이기 위해 FAIL/BLOCKED 항목을 덮어쓰거나 삭제하지 않는다. 수정 후 재실험은 새 run ID와 변경 이유를 사용하고 이전 표본 결과와 구분한다. `full`은 FORMAL_READY 검사에 막혀 있으며 현재 프로필로 강제 실행할 옵션은 없다.

Ollama 버전이나 설정을 변경하는 복구라면 실제 관측으로 새 프로필을 만들고, 합성/native gate 및 새 smoke를 검증한 뒤 **새 run ID**로 실행한다. 새 결과와 이번 결과를 합산하지 않는다. 기존 run의 `source-changes.zip`과 `source-runtime.patch`에는 최초 초기 실행 시점의 구현을 보존했다.

## 공식 소스 및 데이터 준비

정확한 commit은 `dataset-sources.json`, 데이터 hash는 `dataset-prepare-final.json`, 평가 의존성은 `evaluator-requirements.lock.txt`에 있다. τ²-bench는 **v0.2.0**, package metadata는 **0.2.1.dev0**다. 최신 HEAD의 τ-bench 2.0 진단과 혼합하지 않는다. SWE harness는 4.1.0, 데이터는 고정 revision의 Verified 500개다.

소스 배치:

```text
.tmp/iris-benchmark/sources/
  ifeval/instruction_following_eval/  # google-research 고정 revision
  bfcl/                             # gorilla 고정 revision
  tau2-original/                    # τ²-bench v0.2.0
  swebench-verified/                 # SWE-bench v4.1.0
```

잠금 파일의 editable 경로는 현재 workspace의 절대 경로다. 다른 경로에서는 해당 세 repository 경로를 새 위치로 바꿔 설치하고 공식 git revision을 확인한다. google-research의 IFEval 모듈은 evaluator 실행 시 source path로 불러온다. NLTK `punkt`/`punkt_tab` 자료도 설치 환경에 필요하다.

```powershell
uv venv --python 3.12 .tmp/iris-benchmark/venv
uv pip install --python .tmp/iris-benchmark/venv/Scripts/python.exe -r docs/code-review/wave19/evaluator-requirements.lock.txt
.tmp/iris-benchmark/venv/Scripts/python.exe -m nltk.downloader punkt punkt_tab
'{"action":"prepare","sources":".tmp/iris-benchmark/sources","output":".tmp/iris-benchmark/datasets"}' | .tmp/iris-benchmark/venv/Scripts/python.exe -X utf8 -m iris.benchmark.official
```

이미 보존된 환경/데이터에 재개할 때 위 설치·prepare를 반복할 필요는 없다. 공식 source 수정 여부와 실제 version을 runner가 검사한다. 제품 requirements나 개인 Agent 설정을 평가 패키지로 덮어쓰지 않는다.

## 증거와 점검

- `runs/<run-id>/items/*.json`: 원자적으로 저장한 authoritative 문제 결과.
- `manifest.json`: 표본, 프로필, 소스·데이터·코드·패키지 식별자.
- `work/*/attempt-*/model-calls.jsonl`, `work/*/attempt-*/agent|simulator|judge/model-calls.jsonl`: 호출 직후 영속 저장한 사용량과 final/tool 결과. private reasoning 제외. 이전 smoke는 attempt 하위 폴더가 없을 수 있다.
- `summary.json`, `summary.csv`, `results.jsonl`: 완료 결과로 만든 파생 보고서.
- `agent.stderr.log`: 문제별 네이티브 진단. 공식 dataset의 private 필드는 evaluator에만 사용한다.
- `time.json`: 누적 시간과 in-flight 시작 시간. Provider 장애 뒤에는 근본적인 복구와 해당 도구 경로 검증이 필요하며 실패 문제를 재응답시키지 않는다.

```powershell
.venv\Scripts\python.exe -m pytest tests/test_wave19_benchmark_core.py tests/test_wave19_benchmark_provider.py tests/test_wave19_benchmark_adapters.py tests/test_wave19_native_driver.py -q
```

급작스러운 자식 프로세스 종료 후 checkpoint/lock 복구와 시간 초과 시 소유한 자식 트리만 종료하는 실제 프로세스 검사를 포함한다. SWE Docker 경로는 자원 gate에 막혀 실제 patch grading이 미검증이며, Commit 여유 8 GiB와 disk 여유 120 GiB 이상을 확보한 뒤 별도 smoke가 필요하다.
