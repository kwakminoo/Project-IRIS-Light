# Wave 1.9 Final Integration — Phase 01 구현 보고서

2026-12-03 KST. **CPU 구현 완료. 실제 128K 로딩과 설치 IDE 검증 완료. 일반 대화·도구 후속 추론의 최종 검증은 보류.** 성공하지 않은 대화 검사를 완료로 계산하지 않았다.

## 1. 기존 4,096 표시의 직접 원인

일반 모델 선택은 `resolve_iris_agent_inference()`에서 기본 `11434/v1`을 사용했다. 검증된 11437은 `start-verified.ps1 -LaunchIris`가 해당 실행의 환경변수를 바꿨을 때만 연결됐다. 따라서 검증 서버의 설정이 일반 실행에 전달되지 않았다.

`OllamaClient.context_window_layers()`는 `/api/show`의 광고값을 실제 할당으로 쓰지 않는다. Modelfile `num_ctx`도 없고 `/api/ps`에서 로딩된 모델의 `context_length`도 없으면 안전 예산 4,096을 사용한다. 생성 예약 1,024는 `generation_reserve(4096)`의 결과다. 미로딩 GPT-OSS에서 광고값 131,072와 임시 4,096이 함께 표시된 것은 이 경로 때문이다.

GUI는 endpoint를 포함하지 않은 모델명 키로 레이어를 5초 캐시했다. 반면 Sidecar는 자신의 endpoint에서 로딩 및 예산을 계산했다. 주소 차이와 캐시 때문에 GUI와 Core가 서로 다른 상태를 볼 수 있었다. Reasoning Effort 기본값도 GUI에서는 medium, 기존 검증 프로필에서는 high였다.

## 2. 실제 실행 환경 조사

초기 읽기 전용 관측: `environment-before.json`.

| Endpoint | 관측된 역할과 설정 |
|---|---|
| 11434 | 일반 설치 Ollama 0.40.15. 서버 context 32768, Parallel 1, cloud 허용. KV/Flash 설정은 확인되지 않음. 초기 미로딩 |
| 11436 | parser 수정본 0.40.15-iris-parser1. context 32768, F16, Parallel/Max Loaded 1, NO_CLOUD, EAGER. 초기 미로딩 |
| 11437 | 동일 parser 수정본. context 131072, Q8_0, Flash 1, Parallel/Max Loaded 1, NO_CLOUD, EAGER. 초기 미로딩 |

기본 11434를 재설정하면 사용자와 외부 프로그램의 설정을 바꾸거나 서버 재시작이 필요하다. 기존 11437을 제품 프로필 대상으로 재사용하면 이를 피할 수 있다. **11437 재사용을 선택했다.** 서버를 추가로 띄우거나 기존 서버를 종료하지 않았다.

## 3. 프로필과 관측값의 분리

`iris/infrastructure/runtime_profile.py`의 불변 `RuntimeProfile`에는 Provider, 모델명, 검증 digest, Provider 버전 및 실행 파일 hash, endpoint, configured context, generation reserve, safety margin, KV, Flash, Parallel, Max Loaded, reasoning effort, 가중치 양자화, cloud fallback, CUDA loading이 있다.

| 고정된 검증 기준 | 값 |
|---|---|
| 모델 / 가중치 | gpt-oss:20b / MXFP4 |
| 모델 digest | f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe |
| Provider | 0.40.15-iris-parser1 |
| 실행 파일 SHA256 | 5fb90c866378d3e6e22cfb75ed342be06142161356224335c10b7d5568a79987 |
| 프로필 | gpt-oss-20b-128k-q8 |
| 설정 context / 생성 예약 / 안전 여유 | 131072 / 16384 / 4096 |
| 스키마 차감 전 입력 예산 | 110592 |
| KV / Flash / Parallel / Max Loaded | q8_0 / enabled / 1 / 1 |
| 추론 기본값 / cloud fallback / CUDA | high / disabled / EAGER |

기존 `native-payloads.json`에서 확인한 llama-server, ggml-base, CUDA DLL hash도 재사용한다. 모델·Provider·실행 파일·native payload·환경변수·현재 runner 인자가 다르면 검증 완료로 올리지 않는다. 값 재선정, 양자화 비교, context 재탐색은 하지 않았다.

`runtime_snapshot()`은 실제 광고값·할당값·현재 digest/version·PID/생성 시각·환경·runner 관측·검증 상태·마지막 확인 UTC 시각을 별도로 반환한다. 실제 할당이 없으면 null이다. 기존 `ContextWindowLayers`가 requested/configured/allocated/effective를 나누고, `context_budget.py`가 input budget/reserve/margin을 계산한다. `/v1` 요청별 `num_ctx`는 지원하지 않는 것으로 표시한다.

다른 모델에는 이 프로필을 적용하지 않는다. 기본 로컬 11434에서 GPT-OSS 20B를 선택할 때 11437로 해석하며, 명시적인 다른 endpoint와 `api:` 모델은 유지한다. 지원되지 않거나 관측되지 않은 값은 UNSUPPORTED/UNKNOWN 또는 확인 불가다. 별도 endpoint에 같은 이름의 모델이 있다는 이유로 제품 검증을 강제하지 않는다.

## 4. 일반 제품 경로

1. 기존 모델 resolver가 모델별 endpoint를 선택한다. 기본 설정 자체나 전역 환경변수는 수정하지 않는다.
2. 기존 `IrisAgentModelSyncWorker`가 선택 모델의 프로필을 백그라운드에서 준비한다.
3. 기존 generation/embedding 예약을 획득하고 자원 및 Windows/실행 중 WSL 프로세스, GPU, 다른 Ollama 서버의 로딩 상태를 관측한다.
4. PID와 실제 실행 파일/native DLL hash, 서버 환경, 버전, 모델 digest를 확인한다.
5. 11437이 없을 때만 기존 `ollama_server` 기동 함수를 통해 검증된 실행 파일과 자식 프로세스 전용 환경으로 시작한다. 점유된 미검증 서버는 변경하지 않는다. 프로세스 간 OS 파일 잠금으로 중복 준비를 막는다.
6. 기존 `ensure_loaded_context()`로 로딩하고 `/api/ps`를 다시 읽는다. 이미 로딩된 context가 다르면 Cold Load 보호를 적용한 후 native load 요청으로 재할당하고 실제 결과를 확인한다.
7. 로딩 후에도 8GiB Commit 보호를 확인한다. Sidecar는 추론 직전과 도구 후속 추론 직전에도 실제 할당 및 자원 상태를 검사한다.
8. Sidecar의 compressor/context budget과 generation reserve를 실제 할당에 맞춘다. 프로필 이름과 기본 high effort는 기존 turn 전송에 포함된다. 유효한 기존 사용자 effort 선택은 존중하며 UI는 요청값과 Provider 내부 적용 확인을 구분한다.
9. GUI는 같은 resolver로 현재 할당을 읽고, 선택/로딩 완료/대화 종료 시 갱신한다. endpoint를 놓치는 모델명 캐시를 제거했다. 미로딩의 4,096은 보수적 임시값으로 남으며, 이를 기준으로 기존 대화를 자동 압축하지 않는다.

Sidecar의 상태는 MODEL_LOADING, MEMORY_BLOCKED/RUNTIME_BLOCKED로 전달된다. 실시간 관측은 MODEL_UNLOADED, PROVIDER_UNREACHABLE, ALLOCATION_UNSUPPORTED, ALLOCATION_MISMATCH, UNVERIFIED, VERIFIED를 구분한다. 재시작은 새 PID/생성 시각과 `/api/ps`로 다시 확인한다. 이 표시는 실제 추론 성공 자체를 보증하지 않는다.

## 5. 토큰 Tooltip과 사용량

기존 원형 게이지와 작은 HTML Tooltip을 유지했다. Provider/프로필/설정 context/실제 할당/유효 context, 서버 KV·Flash·Parallel, 상태를 추가했다. 시스템/Identity, 현재 사용자 입력, 대화, 압축 문맥, 첨부, Memory/Wiki, 도구 결과, 스키마, 실행 프로토콜, 생성 예약, 안전 여유, 추가 입력 상한을 구분한다.

GUI의 현재 입력 추정과 **직전 요청의 Core 구성 추정**, **직전 Provider 실제 Usage**는 별도 문구로 표시한다. Core는 이미 생성하는 요청에서 스키마 및 출처별 추정을 수집한다. 실행 정책 토큰을 시스템 토큰에서 분리해 이중 집계하지 않는다. 현재 사용자 입력이 대화 추정에 포함됨도 명시한다. 확인할 수 없는 항목을 0으로 채우지 않는다.

이 환경의 GUI Python에는 tiktoken이 없었다. 기존 Core rough estimator와 Provider가 반환하는 실제 usage를 사용한다. 생성 전에는 Core가 덧붙일 Identity/스키마 전체를 알 수 없으므로 현재 GUI 예산은 스키마 전 상한이며, 미측정 항목은 확인 불가다. 별도 LLM 토큰 측정 요청은 없다. 실제 GPU 대화가 완료되지 않아 새 Usage 표시의 GPU 종단 검증은 아직 남아 있다.

## 6. 자원 보호와 기존 기능

기존 Windows 메모리 관측을 재사용한다. GPT-OSS 검증 프로필에만 Cold 24GiB Commit 및 16GiB RAM, Warm 10GiB Commit, 추론 8GiB Commit을 적용한다. 학습 관련 실제 명령줄과 GPU 관측을 확인하며, 단순히 Python 프로세스가 있다는 이유로 학습 중이라고 판정하지 않는다. 관측 실패도 실행을 차단한다.

History Embedding의 기존 슬롯 예약과 backlog 처리를 유지했다. 선택된 GPT-OSS 전용 endpoint를 History에도 전달하도록 수정했다. 생성→도구→후속 생성 구간에는 임베딩이 끼어들지 못한다. 관리 서버에서 생성이 끝난 뒤 임베딩을 처리할 수 있고, 이후 GPT-OSS 재로딩에도 보호 조건을 적용한다. 다른 서버의 로딩된 모델을 강제로 내리지는 않는다. 프로세스 내부 예약이며 외부 앱까지 관리하는 GPU Scheduler는 추가하지 않았다.

자동 fallback은 이 프로필에서 차단한다. 제목/요약 보조 호출도 관리 모델이면 자원 보호가 적용되는 기존 native 호출 경로를 사용한다. 기존 다른 모델·API 설정, 사용자 DB, 프로젝트, 학습 저장소는 수정하지 않았다.

## 7. IDE 설치본 통합

이번 조사 시 설치본의 frontend bundle과 contribution hash는 이미 수정 소스 빌드와 같았다. Phase 04 당시 미반영 상태를 현재 상태로 단정하지 않았다.

반면 TypeScript 플러그인의 package manifest는 동일한데 `deps/typescript/lib` 전체가 설치본에 없었다. 설치 `copytree(ignore_patterns('node_modules', 'lib', '.theia'))`는 하위 플러그인의 lib까지 제거한다. 이 경로를 회귀 검사로 재현하고, 루트 빌드 출력만 제외하도록 수정했다. 이전 Monaco 오류 전체가 이 누락 때문이었다고 단정하지 않는다.

기존 `_sync_prebuilt_frontend()`에 **동일한 플러그인·TypeScript manifest이고 lib 디렉터리 전체가 없는 경우에만** 원자적으로 복원하는 처리를 추가했다. 기존 플러그인 버전·파일을 덮어쓰지 않는다. 전체 설치/repair나 패키지 다운로드는 실행하지 않았다. 실제 설치본에 누락된 120개 파일을 복원하고 전부 소스 hash와 비교했다.

실제 설치본으로 격리 Qt/IDE를 실행해 파일 2개 연속 생성·열기와 기존 파일 수정/readback을 통과했다. 사용자 설정·설치 플러그인·프로젝트를 초기화하지 않았다. 근거: `ide-installation.json`, `ide-restoration.json`, `ide-app-results.json`, `ide-product.log`.

## 8. 변경 파일과 인계

- `iris/infrastructure/runtime_profile.py`: 모델별 선언, live snapshot, 환경·identity 확인, 자원 보호, 준비/잠금, Qt-free Sidecar 경계.
- `iris/infrastructure/iris_agent_client.py`, `ollama_client.py`, `iris/system/ollama_server.py`: resolver, native load 재확인, 관리 서버 기동.
- `iris/engine/runtime.py`, `_sidecar_main.py`: 프로필 전달, 추론 보호, 상태/구성/Usage 전달.
- `iris/runtime/model_activity.py`, `iris/ui/workers/iris_agent_workers.py`, `backend_call.py`: 선택 준비, 임베딩 예약, fallback 및 보조 호출 보호.
- `iris/ui/window/main_window.py`, `iris/ui/widgets/context_ring.py`: 상태 갱신, Tooltip, 임시 예산 압축 방지, History endpoint 일치.
- `iris/system/iris_ide_runtime.py`: 설치 필터와 누락된 동일 버전 TypeScript 라이브러리 복원.
- 회귀: `tests/test_runtime_profile_integration.py`, `test_ide_frontend_sync.py`. 기존 native 요청 fixture는 새 준비 경계를 mock한다. 기존 `test_request_model.py`의 오래된 callback 인수 fixture도 현재 API에 맞췄다.

Phase 02는 `profile_for()`, `runtime_snapshot()`, 기존 `ContextWindowLayers` 및 `context_budget.input_budget()`를 그대로 재사용한다. 검증 서버 실행 파일은 현재 머신의 기존 `.tmp/iris-benchmark/ollama-recovery-bin`에 있다. 파일이 없거나 hash가 다르면 자동으로 일반 Ollama로 대체하지 않고 setup 필요 오류를 낸다. 별도 PC 배포용 검증 바이너리 패키징은 아직 검증되지 않았다.

검증 결과와 별도 잔여 작업은 `02_RUNTIME_VALIDATION_REPORT.md`를 따른다. 작업 시작 전 존재한 `integrations/iris-ide/scripts/test-explorer-chat-drag.cjs` 변경은 보존했다. 커밋·push·전체 pytest·벤치마크·학습은 수행하지 않았다.
