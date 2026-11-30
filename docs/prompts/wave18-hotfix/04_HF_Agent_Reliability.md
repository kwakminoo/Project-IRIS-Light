# 04 — HF Agent Execution Reliability & Differential Evaluation

**Mode:** Plan → Agent. Plan에서 호출 관계와 실패 경계, 변경 파일, 회귀 및 실험 순서를 조사한 후 해당 계획만 실행한다. 원본 HF-05. Master, 실행 계획, tracker, 01~03 handoff와 검증 계약을 먼저 읽는다. 이전 정상 Engine/Native/MCP/Orchestration을 재작성하지 않는다.

## 1. 공통 대조 실험
Control, L, C, F의 동일 합성 작업: Native search→read, MCP, mixed, Shell, Todo, Clarify, Delegate, Memory, Skill, Routine. 모델 응답 경계에 scripted response 주입하여 실제 Parser/Engine/Policy/Approval/Dispatcher/Tool/GUI/DB를 검증. 실제 모델 auto tool choice 평가와 강제 호출 진단을 분리. 기존 10회/5회 성능 목표 및 사전 공통 표본, 양자화/Context/temperature/reasoning/budget, matched-context/native-capability, first vs recovery, 실제 분모를 Master대로 기록. 핵심 결함 Mixed/Todo/Skill 우선. GUI 특이 문제는 동일 조건 Headless 대조. 모든 실패 raw trace 보존. 실제 사용자 데이터 외부 전송 금지.

## 2. Todo Host Evidence
D-W18-TODO-HOST-PROOF `expected one host proof, got 0`. Todo Store/HostEvidenceLedger/todo_host.py/expected_action/session/turn/tool_call ID/result/token mint-consume/completion 실제 호출 조사. 올바른 host success에 proof 누락이면 구현 결함; 도구 미호출은 model output/prompt/schema/recovery/Provider 분석. token 조건 약화/모델 발급 금지. 성공 action만으로 자연어 목표 완료 인정 금지; 목표의 실제 결과 조건 검증. 외부/재사용/실패 evidence 거부, 복수 활성 작업 모호성, 부분 완료, 의존성, 취소/재시작. 정확한 입력으로 실제 GUI/DB end-to-end 및 live 정상 흐름 증명. Clarify 5/5 기존 성공을 보존하고 GUI 응답→trusted ticket→resume, scope/만료/중복/취소/재시작 회귀.

## 3. Skill Reuse
D-W18-SKILL-REUSE. skill.list/view/manage, store, approval, schema exposure, 기존 context injection, 실제 내용 활용 경계 조사. 이미 신뢰된 현재 문맥의 경우 불필요한 재호출 강제 금지; 새 skill 조회가 필수인 작업은 사전에 알 수 없는 합성 마커/실제 최신 내용으로 검증. create/update/disable/enable/reuse/archive 실제 host evidence와 데이터, scope, path traversal 및 권한 상승 거절. 모델이 결과를 추측한 것과 실제 적용 구분.

## 4. Mixed GUI timeout
D-W18-GUI-TOOLS-MIXED: 180초 GUI 상태 미도착. provider start, first token, tool call/parse, approval, Native execution, MCP execution, tool result, 후속 provider request, final response, TurnFinished, GUI landing, DB persistence 단계별 timestamp/correlation. 모델 추론/queue/Context/host 정체/event 누락/harness 중 어디가 원인인지 분리. timeout 증가만으로 해결 금지. 정상 장시간 작업의 진행 상태/취소 보장. 실제 GUI 동일 작업 및 Headless 비교.

## 5. Delegate
D-W18-DELEGATE-LIVE 기존 functional 5/5 유지. 실제 child Engine 실행, parent/child correlation, 독립 context, 권한 교집합/Tool Scope, depth/concurrency/time/token budget, provider usage, cancel propagation, 결과 DB/GUI, child reap. 02 lifecycle 수정과 연계. 근사 token 제한을 hard total cap이라고 주장 금지; 강제 가능한 한도와 관측/추정 구분. 권한 상승·취소·예산 초과 안전 거절 및 정상 종료 검증.

## 6. Completion & Recovery
Model attempted false completion / IRIS rejected / IRIS accepted를 분리. 실제 file/content/command stdout/search/MCP/부분 작업/cancel/approval proof 없이 success 금지. 일반 대화에 도구 강제 금지. 올바른 도구 호출이 실패하는 구현 결함을 red-first로 수정. 안전한 읽기/부작용 없음이 확인된 복구만 bounded retry, uncertain side effects 재실행 금지. 안전 실패를 작업 성공으로 집계하지 않는다. 실제 사용자 목표/구조화 상태/최종 응답 일치.

## 7. 원인 판단 및 검증
Control FAIL→엔진/하네스 우선; Control PASS + Local FAIL + Cloud20B PASS→로컬 환경/연동 우선; 두 20B FAIL + F PASS→모델/공통 조건; 모두 live FAIL→공통 Prompt/Schema/Provider/모델 원인 조사. 이는 가설이지 확정 규칙이 아니다. Master M2의 6조건 충족 시만 MODEL_LIMITATION, 미확정 UNRESOLVED. Track A 정상·실패 전수 PASS, 실제 지원 모델의 핵심 기능 정상 증거 필수. 각 모델 반복 지표를 정직하게 기록. API 한도 시 사전 공통 표본 유지. 02/03 회귀 포함.

## 8. 산출물
`docs/code-review/wave18-hotfix-agent-reliability-report.md`, `wave18-hotfix-model-comparison.md`, tracker/root-cause matrix 갱신, `.tmp/wave18-hotfix/04/`, `wave18-hotfix-stage-04-handoff.md`: 최초 실패/수정 후 결과, source fingerprint, A/B/C와 각 모델 결과, 미해결 결함/증거/05 인계. 다음 단계 자동 실행 금지.
