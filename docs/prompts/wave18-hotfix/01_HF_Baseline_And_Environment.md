# 01 — HF Baseline, Root Cause & Test Environment

**Mode:** Agent (초기 조사 필요 시 Plan). **원본:** HF-01, HF-02 및 HF-00 계약.
먼저 `00_MASTER_Common_Contract.md`, 저장된 실행 계획을 읽고 모든 규칙을 적용하라. 이 단계만 수행한다. 실제 프로덕션 코드의 다른 기능 수정은 후속 단계로 남긴다. 테스트 환경 결함 수정과 기준선 수집은 수행한다.

## 1. HF-01 Baseline / 실패 재현
현재 HEAD, branch, status, working tree, source fingerprint, 사용자 변경, 설치/선택 모델, Ollama 버전, GPU/RAM, product/Core/Voice Python 및 의존성, active slot, upstream PIN/manifest/lock/provenance, Native Tool/Control/MCP catalog, GUI/Headless 경로, 저장소/설정, Setup 및 소스의 일치 여부를 확인한다. 이전 `fed0c88` 및 precommit 검증 지문과 차이 기록. 이전 문서와 `.tmp` 증거의 접근성 확인.

Master의 9개 결함 및 추가 검증 공백 전부를 root-cause matrix에 등록한다. 기존 실패의 재현 조건/명령/환경 차이/실제 호출 경로/Provider request-response/Tool Call 및 host result/GUI 상태/로그/exit code/원인 후보/현재 재현 여부/심각도/담당 단계 기록. 현재 재현하지 못한 간헐적 Qt 오류를 CLOSED 하지 않는다. 현재 실행 가능 범위에서 원래 실패를 재현한다. 오래 걸리거나 충돌 위험 있는 재현은 격리된 자식 프로세스로 실행하고 02/04와 연계한다. 전체 baseline pytest 및 FPR 계약, 대표 GUI/Headless 시나리오를 가능한 범위에서 확인한다. 실패 보존.

## 2. HF-02 모델 및 환경 Preflight
Master M3의 Control/L/C/F만 텍스트 대조군으로 사용. 기존 IRIS Provider 조회 기능과 Credential Store로 NVIDIA `/models`, 두 후보 ID, chat, streaming, tool call, tool result 후속 응답, finish reason, capability, timeout/rate-limit 처리를 확인한다. 모델 목록과 실제 접근을 분리한다. 실패는 authentication/access denied/model unavailable/rate limited/service unavailable/unsupported tool calling/provider integration defect로 분류. 비밀이나 실제 사용자 데이터는 외부 전송/로그 금지. 무료 한도 및 승인 범위 불명확하면 사용자에게 별도 요청하고 선택 비교군 BLOCKED로 기록, 로컬·Control 진행. 무단 유료 사용/자동 모델 교체 금지.

동일 합성 시나리오와 초기 상태, 권한, tool catalog, 예산, 성공 기준, unique marker, 온도/reasoning/양자화/모델 버전/Provider 기록 기준을 고정한다. matched-context 및 native-capability 실험 계획과 사전 공통 표본, 중단 조건, rate limit 대응을 문서화. 결정론적 fixture는 Provider 응답 경계에만 주입하고 실제 Engine/GUI/Policy/Dispatcher 사용. 이미 있는 validate_wave17 및 테스트 fixture를 조사해 재사용. 구현 세션에서 전체 비교 실험은 04/06에 수행한다.

## 3. pytest 선택 의존성 수정
D-W18-PYTEST-TTS-HF: `tests/test_tts_service_contract.py::CachedModelResolveTests`, `services/voice_runtime/tts_service.py:resolve_cached_tts_model` 조사. 기존 실패 `ModuleNotFoundError: huggingface_hub`, 문자열 mock.patch가 optional import를 강제하는지 확인. 실제 product/voice Python 각각의 계약을 확인하고 설치/미설치 양쪽 동작을 보존하는 red-first 테스트 작성. 적절한 fixture/경계 주입/명시된 테스트 의존성으로 해결. 제품 Python에 불필요한 음성 의존성을 무조건 추가하지 않는다. 기존 cached snapshot local_files_only 및 uncached repo ID 의미 유지. 집중 테스트와 전체 first-party pytest, 기존 Qwen3-TTS live 합성 회귀(가능한 실제 Voice Runtime) 수행. 환경 오류와 제품 오류 분리. 실패를 skip으로 숨기지 않는다.

## 4. 종료/산출물
- `wave18-hotfix-baseline.md`, `wave18-hotfix-root-cause-matrix.md`, `wave18-hotfix-tracker.md`, `wave18-hotfix-verification-contract.md` (모두 docs/code-review 아래)
- preflight/실험 계획 및 결과 `wave18-hotfix-model-comparison.md` 초기본
- `.tmp/wave18-hotfix/baseline/`, `.tmp/wave18-hotfix/01/` 증거, source fingerprint
- `wave18-hotfix-stage-01-handoff.md`: 환경·모델·fixture·pytest 결과, 02 Qt 재현 명령과 열린 원인, 제한 사항

다음 단계 진입 가능 조건: 기준선 및 계약 고정, 모델 접근 상태 분류, pytest 원인 수정 또는 실제 blocker 명시, 후속 단계가 재현 가능. 전체 Wave GO 금지. 02 자동 착수 금지.
