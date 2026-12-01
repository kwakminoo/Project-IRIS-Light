# Wave 1.8 Hotfix 2 — Master Common Contract

## 1. Project Information

- Repository: [https://github.com/kwakminoo/Project-IRIS-Light](https://github.com/kwakminoo/Project-IRIS-Light)
- Baseline commit: `ef303f97553b8c45991a14cf8add35d4cf7d8706`
- Current phase: Wave 1.8 Final Stabilization & Certification
- Target phase: Wave 2 (U07–U11)
- Current certification: NO-GO

이번 작업은 Wave 1.8을 재구현하거나 신규 기능을 개발하는 작업이 아니다. 기존 Hotfix의 성과를 유지하면서 남아 있는 결함과 검증 공백을 해결하고 독립적으로 재인증하는 작업이다.

## 2. Mandatory Reading

작업 전 다음 문서와 관련 소스코드를 확인하라.

- AGENTS.md 및 저장소 내 개발 규칙
- docs/prompts/wave18-hotfix/00_MASTER_Common_Contract.md
- docs/code-review/wave18-hotfix-final-verdict.md
- docs/code-review/wave18-hotfix-gate-results.md
- docs/code-review/wave18-hotfix-independent-verification.md
- docs/code-review/wave18-hotfix-independent-model-comparison.md
- docs/code-review/wave18-hotfix-root-cause-matrix.md
- docs/code-review/wave18-hotfix-wave2-handoff.md

기존 Common Contract의 안전성, 권한, 실행 증거, 인증 기준을 상속한다. 새로운 계약이 기존 통과 기준을 약화해서는 안 된다.

## 3. Core Engineering Principles

1. Sequence Work into Verifiable Units
2. Fix Root Causes
3. Laziness Protocol
4. Prove It Works
5. Test First, Fix Only When Necessary
6. Preserve Existing Working Features
7. Evidence Before Certification

제품 코드 수정 전 반드시 결함을 재현하거나 명확한 코드 수준의 원인과 실패 테스트를 확보하라.

테스트가 이미 정상적으로 통과한다면 불필요한 제품 코드 수정이나 리팩터링을 수행하지 마라.

## 4. Known Baseline

이전 독립 검증 결과는 참고 자료이며 현재 소스의 PASS 증거로 자동 승계하지 않는다.

- pytest: 1431 passed / 3 skipped
- FPR-13: 24 PASS / 1 UNVERIFIED
- Local Native: 10/10
- Local MCP: 10/10
- Local Mixed: 10/10
- Local Todo: 4/5
- Local Clarify: 5/5
- Local Delegate: 3/5
- Nemotron Native: 1/1
- Nemotron Mixed: 수정된 하네스에서 2/2
- NVIDIA Cloud GPT-OSS: 환경 차단
- Hermes: 202 classified / 5 PASS / 13 PARTIAL / 184 UNVERIFIED
- Wave 2 Entry: NO-GO

## 5. New P1 Defect

Defect ID: HF2-P1-STARTUP-SINGLE-INSTANCE

사용자가 IRIS를 실행하면 이미 실행 중이라는 메시지가 표시되어 정상적인 프로그램 실행이 방해되는 문제가 발생했다.

이전 Wave 1.8 Hotfix의 Qt 종료 처리, Sidecar 정리, Worker 종료, 단일 인스턴스 관리와의 연관성을 조사하되 원인을 미리 확정하지 마라.

이 문제를 첫 번째 작업 단계에서 최우선으로 처리하라.

## 6. Three-Track Verification

Track A — Deterministic Product Correctness

- 모델 응답 경계에서만 통제된 응답 주입
- 실제 Parser, Engine, Policy, Approval, Tool Dispatcher, Host Evidence, GUI, DB 경로 유지
- 정상 및 실패 시나리오 검증

Track B — Live Model Performance

- 실제 모델의 자율적인 도구 선택
- 실제 실행 및 완료 여부 검증
- 모델 실패와 제품 실패 분리

Track C — Environment & Infrastructure

- Ollama 및 NVIDIA Provider
- Windows 프로세스와 GUI
- IDE Control
- Installer 및 Clean Windows
- 외부 의존성

세 Track의 결과를 서로 대체하지 마라.

## 7. Fixed Model Policy

다음 세 모델만 공식 비교 대상으로 사용한다.

L: Local Ollama

- `gpt-oss:20b`

C: NVIDIA Free Cloud

- `openai/gpt-oss-20b`

F: NVIDIA Free Cloud

- `nvidia/nemotron-3-ultra-550b-a55b`

NVIDIA는 사용자가 승인한 무료 엔드포인트만 사용한다.

유료 API 호출, 임의 모델 대체, 결제, 새로운 과금 서비스 사용을 금지한다.

모델이 제공되지 않거나 인증이 불가능하면 ENVIRONMENT_BLOCKED로 기록하고 나머지 작업을 진행한다.

## 8. Failure Classification

모든 실패를 증거에 따라 다음으로 분류한다.

- IMPLEMENTATION_DEFECT
- MODEL_LIMITATION
- TEST_HARNESS_DEFECT
- ENVIRONMENT_BLOCKED
- MIXED_CAUSE
- UNRESOLVED

MODEL_LIMITATION 판정에는 기존 Common Contract의 6개 조건을 모두 적용한다.

증거가 부족한 경우 UNRESOLVED를 유지한다.

## 9. Forbidden Actions

- 테스트 통과 기준 완화
- 근거 없는 timeout 증가
- 실패 테스트 삭제 또는 임의 skip
- 제품 경로를 과도하게 mock하여 가짜 PASS 생성
- 실패 기록 삭제
- 모델 강제 도구 선택 결과를 자연 실행 성공으로 집계
- 검증되지 않은 기능을 PASS로 표시
- 기존 사용자 데이터 삭제 및 초기화
- 무관한 프로세스 강제 종료
- API Key, Token, Credential 노출
- Git reset --hard, 무단 변경사항 폐기
- 사용자 승인 없는 commit, push, release 및 실제 마이그레이션
- 승인되지 않은 Wave 2 개발 시작

## 10. Evidence and Documentation

작업 시작 시 Git 상태, HEAD, 환경 정보, 소스 fingerprint를 기록한다.

다음 경로를 사용하라.

- docs/prompts/wave18-hotfix2/
- docs/code-review/wave18-hotfix2/
- .tmp/wave18-hotfix2/

각 단계별로 다음 내용을 남긴다.

- 실행 명령
- 환경 및 소스 fingerprint
- 변경 파일
- 최초 실패 기록
- 원인 분석
- 수정 전후 결과
- 실제 테스트 횟수
- PASS / FAIL / PARTIAL / BLOCKED
- 남아 있는 위험
- 다음 단계 인수인계

민감정보는 마스킹한다.

## 11. Stage Execution

각 단계는 독립적으로 실행한다.

Stage 01: Startup Recovery & Deterministic E2E\
Stage 02: Live Model & Lifecycle\
Stage 03: Product & Environment\
Stage 04: Independent Recertification

환경 차단으로 일부 항목을 수행하지 못하더라도 관련 없는 테스트까지 중단하지 마라.

현재 단계의 결과와 인수인계 문서를 작성한 후 종료하라. 다음 단계를 자동으로 시작하지 마라.

## 12. Initialization

현재 계약을 다음 파일에 저장한다.

docs/prompts/wave18-hotfix2/00_MASTER_Common_Contract.md

기존 파일 및 사용자 변경사항을 보존한다.

이 계약과 함께 전달된 Stage 프롬프트만 실행하라.
