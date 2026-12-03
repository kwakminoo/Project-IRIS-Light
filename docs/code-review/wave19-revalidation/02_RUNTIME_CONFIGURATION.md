# Wave 1.9 Revalidation — 실제 런타임

2026-12-03 KST. 선언값과 실측을 구분한다. 전용 `http://127.0.0.1:11437`에서 기존 검증 launcher로 로딩하고 `/api/ps`, 실행 중 프로세스 인수, 서버 환경 및 로딩 로그를 대조했다.

| 항목 | 설정 및 확인 |
|---|---|
| 모델 | GPT-OSS 20B, 20.9B MXFP4. digest `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe` |
| 가중치 | 기존 GGUF blob `8ecb5d4ad6172c63f9cbf1a07a04e525985a8a11a6e516da02b674c4010de716`. 모델 show에 ADAPTER 없음. 새 학습/병합/다운로드 없음. |
| Ollama | 기존 로컬 parser 복구판 `0.40.15-iris-parser1`. 순정 가중치와 수정 provider를 구분하며 공식 배포 바이너리라고 부르지 않는다. |
| GPU | NVIDIA GeForce RTX 5070 Ti, nvidia-smi 총 16,303 MiB |
| Context | 실제 `/api/ps.context_length=131072`, llama-server `-c 131072`, `n_ctx_seq=131072` |
| Parallel | 서버 `OLLAMA_NUM_PARALLEL=1`, runner `-np 1`, 실행기 C만 직렬 실행 |
| 입력 | 110,592: system/identity/policy/history/current input/tool schema/tool results를 포함한 전체 입력 상한 |
| 생성 | 호출당 16,384. 원본 model-calls의 max_tokens 및 provider usage로 확인 |
| 안전 여유 | 4,096. `110592 + 16384 + 4096 = 131072` |
| Reasoning | High, 기존 `request_payload()` 및 Sidecar benchmark 설정 사용 |
| KV Cache | runner `--cache-type-k q8_0 --cache-type-v q8_0`, 실제 K/V Q8_0 할당 로그 |
| Flash Attention | `--flash-attn on`, 실제 `flash_attn = enabled` |
| 압축 | benchmark 기존 계약 off. 문맥 축소로 실패를 숨기지 않는다. |
| Cloud | 전용 서버 `OLLAMA_NO_CLOUD=1`, evaluator/agent socket loopback 제한. fallback 없음. |
| Sampling | temperature=1, top_p=1, seed=123 전달. seed backend 결정론 및 모든 sampling 조건은 기존과 같이 미검증. formal_ready=false 유지. |
| 작업 한도 | τ² 900초, SWE 1,800초(평가 예약 600초), 역할별 최대 모델 60회/도구 80회/총 생성 262,144. 공식 τ² max_steps=100/max_errors=10. |

모델 `show.details.parent_model=dhiltgen/gpt-oss:20b-llamacpp`는 기존 Ollama 패키징 계보다. 이 작업은 독립적으로 원 배포 가중치 전체의 동일성을 재입증하지 않았으며, 기존 검증된 model digest와 무어댑터 설정을 고정했다. 사용 중인 GPU/native payload와 바이너리 해시는 기존 launcher에서 검증했다.

## 자원과 격리

시작 시 GPT-OSS가 미로딩이었고 다른 Ollama 서버에도 모델이 없었다. cold-load 이전 Commit 여유 약31.75 GiB, 로딩 후 약12.30 GiB, 최종 실행 전 약12.07 GiB로 기존 cold 24/warm 10/호출 중 8 GiB 보호를 통과했다. 실제 byte 값은 JSON이 기준이다. Docker Linux 메모리는 24,698,347,520 bytes, 여유 디스크는 약172.6 GiB다. 보호 기준을 낮추지 않았다.

Windows/Ubuntu/docker-desktop 프로세스에서 학습 프로세스는 관측되지 않았다. 기존 IRIS 및 voice 서비스의 GPU context가 존재한다. 이는 추가 LLM/학습 실행 증거가 아니며 이 작업은 해당 사용자 서비스를 종료하지 않았다. 별도 음성 입력이나 사용자 앱 추론까지 프로세스 간에 강제로 막는 기능은 없다. 다른 Ollama 포트는 모델 없음, LLM runner는 1개를 확인했다. Docker 시작 시 기존 Forecity 서비스 4개가 자동 시작했으며 임의 중지하지 않았다.

`retail:20` 최초 실행은 813.61초에 simulator의 다음 호출 전에 Commit 8 GiB 보호가 발동해 중단됐다. 모델·평가기 오답이 아니라 ENV_FAIL이며 공식 score=null이다. 중단 후 약9 GiB로 warm-start 기준에도 미달했다. 별도 사용자 분석 프로세스와 앱을 임의 종료하지 않고 자원 정리를 요청했고, 사용자가 직접 사용하지 않는 앱을 정리했다. 이후 `preflight-recovered.json`에서 Commit 약23.58 GiB 및 동일 런타임을 확인했다. 보호/토큰/모델/코드/시간 상한을 변경하지 않았다. 원본 ENV_FAIL을 보존했다. `wave19-revalidation-phase01-retail-02`는 준비만 했고 추론하지 않았다. 이후 Phase 03 구현 완료를 기다렸다가 동일 6개를 새 실행에서 측정한다. 자원 정리 전후 지연 시간을 동일한 통제 환경의 성능 비교로 사용하지 않는다.

## τ² 프로토콜 범위

공식 v0.2.0 UserSimulator/Orchestrator/도구/종료/채점 코드를 그대로 사용한다. 이전 IRIS 프로토콜대로 Agent와 UserSimulator를 순차적인 로컬 GPT-OSS 세션으로 연결한다. 공식 기본 user 모델은 GPT-4.1/temperature 0이며 이 작업은 GPT-OSS/temperature 1이다. 별도 규칙 기반/스크립트 사용자 대체물을 만들지 않았다. 공식 evaluator가 계산한 raw reward와 공식 기본 프로토콜 충족 여부를 별도 보고한다. 기본 프로토콜과 동등한 공식 점수·리더보드 결과를 주장하지 않는다. 클라우드 제한 때문에 기본 GPT-4.1 프로토콜은 실행하지 않는다.

## 증거와 재현

- `profile.json`, `selection.json`: 실행 전 동결 설정 및 6개 ID.
- `.tmp/iris-benchmark/runs/wave19-revalidation-phase01-01/manifest.json`: 실제 per-benchmark 상한, 데이터 hash, 설치 Core/평가기 패키지와 소스 식별.
- `.tmp/iris-benchmark/revalidation-phase01/environment-before.json`, `runtime-loaded.json`, `preflight-ready.json`, `runtime-log-extract.txt`, `runtime-launch.log`, `docker-info.json`.
- 원본 서버 로그 `.tmp/iris-benchmark/gpt-oss-128k/20261202-155736/server.stderr.log`.

```powershell
.venv/Scripts/python.exe -m iris.benchmark.runner --run-id wave19-revalidation-phase01-01 --stage essential --benchmarks tau2 swebench --tracks C --profile docs/code-review/wave19-revalidation/profile.json --plan docs/code-review/wave19-revalidation/selection.json --allow-pilot --time-budget 10800 --resume
```

`--allow-pilot`는 기존 공식 전체 평가 gate를 변경하지 않는 관측 프로필 표본 실행 옵션이다. source/profile이 변경되면 같은 run으로 재개하지 않는다. 이번 Phase 01 이후 위 명령으로 전체 평가를 시작하지 않는다.

## Phase 03 완료 후 재개

재개 직전 다른 Ollama 포트와 전용 포트 모두 모델이 미로딩이었다. 기존 guarded launcher로 같은 모델을 로드했으며 runtime 설정을 다시 확인했다. `resumed-preflight.json`에서 Commit 여유 23,850,102,784 bytes(약22.21 GiB), 학습 및 다른 LLM 추론 부재, 동일 digest/context/Q8/FA/parallel 조건을 확인했다. 보호 기준을 낮추지 않았다.

정상 설치기 update + 실제 GPT-OSS marker 응답 검사 성공 뒤 새 Core를 활성화했다. `installed-core-resumed.json`에 슬롯·복구 슬롯·manifest·source hash가 있다. `resumed-source.zip`과 `resumed-source-identity.json`에 실행 소스를 보존했다. `resumed-profile.json`은 기존 추론 설정을 유지하고 source version만 갱신했다. `resume-focused.xml`은 관련 80 passed다.

재개 실행 ID는 `wave19-revalidation-phase01-03`, profile은 `resumed-profile.json`이며 나머지 실행 옵션/selection은 위와 동일하다. 새 manifest는 `.tmp/iris-benchmark/runs/wave19-revalidation-phase01-03/manifest.json`에 있다.
