# 03 — HF Context & Provider Effective Closure

**Mode:** Agent (복잡한 변경이 필요하면 짧은 Plan 후 Agent). 원본 HF-04. Master, 실행 계획, tracker, 01/02 handoff를 먼저 읽는다. 이 단계만 실행.

## 1. 기준 및 근본 원인
D-W18-CONTEXT-EFFECTIVE: advertised 131072, configured 64000, observed 4096. 기존 W18에서 /v1에 미지원 num_ctx를 보내지 않고 Modelfile/보수적 budget을 사용한 구현을 보존한다. 현재 코드를 직접 확인한다. Ollama 실제 버전, 모델 설정, Native API vs OpenAI-compatible API, Modelfile, `/api/ps`, GPU/RAM 사용량, OOM/runner crash, 모델 로딩/연결 실패, GUI/Headless payload 차이를 조사한다. 격리 환경에서 실제 Context 변경을 검증한다. 사용자 모델 태그/설정 영구 변경 금지. 모든 환경에 64000 강제 금지.

## 2. 구현 계약
Advertised / User Configured / Requested / Effective Loaded / Safe Usable Budget / Observed Prompt Tokens / Completion Tokens / Reasoning Tokens(제공 시) / Reserved Output / Tool Schema Budget / Memory/Wiki/Attachment Budget를 분리하고 필요 UI/로그에 정직 표시. 관측 불가 Provider는 UNKNOWN/ESTIMATED 구분. 현재 요청, 현재 Tool Result, 승인/경로, 작업 상태를 무분별하게 제거하지 않는다. 부족하면 기존 압축·관련 도구 제한 또는 명시적 제한 안내. 고급 동적 profile 및 압축 최적화는 Wave 2. 실제 4096 자체는 결함이 아닐 수 있으나 설정 허위 표시, 미지원 옵션 적용 주장, context overflow 무시, 정상 지원 범위 작업 정지/비정상 종료, 사용 가능한 context의 설정 결함은 수정한다.

Provider 공통 계약: normal chat, Tool Calling, tool_call_id, Tool Result, streaming, reasoning content, finish reason, error, cancellation, capability detection. Ollama와 NVIDIA OpenAI-compatible 응답 차이는 기존 adapter에서 처리. model picker의 미설치/삭제/연결 실패 후 선택 보존, 비지원 Tool/Vision/Streaming의 안전한 오류, 정상/비정상 종료, 도구 실행 후 Provider 장애로 인한 부작용 재실행 방지. 실제 가능한 범위에서 두 종류 API와 3개 모델을 preflight 및 대표 요청으로 비교. cloud quota/접근 실패는 Master대로 분류. raw payload는 합성 정보만 기록.

## 3. 검증
red-first contract, 실제 `/api/ps` 및 설정 대비 관측 증거, 짧은/긴 대화, 대량 schema/결과, Memory/Wiki/첨부 혼합, overflow, 정상·비정상 스트림, unsupported capability, 모델 삭제/연결 복구, OOM 안전 처리. Control+실제 모델, GUI/Headless 동일 조건 payload 및 실제 동작 비교. 동일 context 비교와 native-capability 비교를 구분한다. Local/Cloud 20B 및 Nemotron 설정 차이 기록. 실제 사용 가능한 window에서 대표 작업 수행 및 초과 시 안전 실패 확인. 기존 회귀 테스트를 유지한다.

## 4. 산출물
`docs/code-review/wave18-hotfix-context-provider-report.md` (추가 세부 보고서), `wave18-hotfix-model-comparison.md` 및 tracker/root-cause matrix 갱신, `.tmp/wave18-hotfix/03/`, `wave18-hotfix-stage-03-handoff.md` (실효 Context/표시/Provider 증거, 수정/실패/비교 환경, 04에서 사용할 고정 조건, source fingerprint). 다음 단계 자동 실행 금지.
