# Wave 1.9 Phase 04 — Final Status

2026-12-04 KST.

## 최종 판정

**확인한 제품 요청 경로의 모델 주도 오케스트레이션 전환은 완료로 판정한다. 공식 벤치마크 재개는 `READY WITH LIMITATIONS`다.** 이 판정은 지원되는 기존 로컬 평가 환경에서 실험을 재개할 수 있다는 뜻이며, 전체 category 지원·공식 leaderboard 제출·모든 모델 작업 성공을 보장하지 않는다.

모델이 선택한 도구만 실행하고, Host는 권한·스키마·세션·경로·실행 결과를 검증했다. T11의 잘못된 완료 보고는 거절됐고 모델이 수정했다. T12의 실제 재시도는 모델이 선택했다. 반대로 T09/T10/T12 및 추가 S01에서 드러난 판단 실패는 Host 규칙으로 숨기지 않았다.

## 목표 및 완료 조건

| 조건 | 판정 / 증거 |
|---|---|
| 자연어 요청 분류·작업 도구 선택·우회 인터셉트 제거 | 제품 지원 경로에서 확인. 비활성 helper와 외부 opt-in 기능은 별도 명시 |
| 암묵 파일쓰기/코드실행/Host 추가 read 제거 | 정적 호출 경로와 실모델 T01–T04, T10, T12에서 확인 |
| 자연어 완료/추가 작업 판단 제거 | 구조화 Host 검증. final JSON/완료 문구를 실행·성공으로 승격하지 않음 |
| 모델 주도 탐색 및 exact 도구 호출 | 기본 Native/MCP 요청 및 benchmark smoke 확인 |
| 안전·실행 증거 | 기존 gate/승인 원장/경로/중첩 schema/실제 readback/exit/typed MCP 결과 보존 |
| 컨텍스트 최적화 | discovery/deferred schema·예산 유지, 실제 131,072 할당·16,384 생성·Q8/FA/parallel1 확인 |
| 실제 런타임 반영 | 현재 설치 Core 2,901파일 일치, 새 Sidecar 실행, 관리 Skill/v46/Auto 정렬 |
| 신뢰성 있는 기록 | model call/result/status와 Host validation 분리. 이번 fixture 기록 training_eligible=false |
| 필수 구조/안전 관련 회귀 | 이번 변경 관련 고유 43개 통과; 이전 전체 검사 재실행으로 부풀리지 않음 |
| 실제 모델 작업 성능 | 기본 PASS9/PARTIAL2/FAIL1. 구조화 최종 보고는 T11만 검증 완료; 개선 필요 |

모든 저장소 코드의 의미 규칙 제거는 완료라고 주장하지 않는다. R64 TTS와 upstream 선택 기능 R43/R44/R68, 미사용 legacy 정의가 남는다. 제품 경로 밖의 범위는 [06 보고서](06_FINAL_RULE_REMOVAL_REPORT.md)에 활성 조건까지 적었다.

## 누적 제거 및 이번 수정

- Phase 01 선정 함수185개 중 **73개 정의 삭제**, 112개 잔존을 현재 AST로 확인했다.
- Semantic/Implicit40개 R 묶음 중 **36개 제품 경로를 제거·분리·비활성화**했다. 혼합 묶음의 안전·기술 부분은 보존했다.
- **19개 E 경로 변경**. 이미 비활성이던 경로의 정리와 기록 경로 변경도 포함하며 규칙 수와 별도로 집계했다.
- Phase 04 직접 수정: 구버전 duplicate Skill 우선선택 문제, 없는 완료 보고 capability를 요구하는 지침 문제. 실제 설치 관리 지침·Auto 설정 정렬.
- 별도 planner, intent classifier, 키워드→도구 매핑, 강제 도구 선택, 모델 품질 보정용 복구 코드는 추가하지 않았다.

## 공식 벤치마크 진입 판정

기존 `LocalSession.iris → agent_worker → 공통 Sidecar/Core → native driver → 공식 도구/평가기`를 추적했다. 자동 task 복구/keyword routing을 전제로 한 실행은 없다. Core의 final/정확한 이름 검증과 제품 discovery를 공유한다.

공식 도구는 평가기의 격리 simulator/컨테이너가 실행한다. 제품 UI의 `Engine` 승인·완료 보고 DB를 그대로 통과하는 동일 wrapper는 아니다. 이 transport 차이를 “제품 전체와 완전히 동일한 실행 스택”으로 표현하지 않는다. **의미 결정·탐색·도구 요청은 같은 Sidecar/Core**가 수행하고, 공식 도구 응답은 같은 모델 turn으로 돌아온다. 평가용 입력 투영·채점·submission-only 계약은 유지했다. 전체 제품의 승인 UX를 benchmark 점수로 검증할 수는 없다.

이번 발견된 CONTEXT 결함은 공통 policy를 실제 capability 목록으로 구성하여 수정했다. 제품/benchmark 분기나 과제명 규칙이 아니다. `todo.manage` 없는 catalog에는 없는 report 도구를 요구하지 않는다. 실제 benchmark worker의 nonce 도구 smoke가 성공했다.

| 벤치마크 | 재개 판정 | 이번 확인 / 제한 |
|---|---|---|
| BFCL V4 | READY WITH LIMITATIONS | 공식 패키지 import, native submission/result 순서·거절·예산 계약, 공통 실제 worker smoke 통과. 지원 category만 실행; 기존 memory/long task 예산 미채점과 외부 서비스 미지원 유지 |
| Tau2-Bench | READY WITH LIMITATIONS | 공식 패키지 import와 공통 native transport 확인. 이번 domain simulator 전체 실모델 실행은 없음; 기존 domain/환경 범위를 유지 |
| IFEval | READY WITH LIMITATIONS | pinned source의 instructions_registry import, tool-free provider/예산 경계 확인. 전체 instruction 채점 미실행, 기존 생성 시간 제한 유지 |
| SWE-Bench Verified | READY WITH LIMITATIONS | Docker Server 29.8.0, 고정 평가 이미지 확인, network-none Linux 컨테이너의 resource/swebench import 성공. 준비된 image/spec 범위만; 전체500 문제 image 준비·회귀는 하지 않음 |

Windows host에서 SWE `import resource`가 실패하는 것도 관측했다. 기존 설계는 Linux evaluator container이며 그 **실제 의도된 환경**에서 import가 통과했으므로 Windows native 실행 가능으로 오보고하지 않는다. 평가 이미지: `sha256:51e1115629bdd035bdf617855bee9e28b5124325131aad68db775f317e1abf46`.

이번 Phase의 공식 점수는 **없다**. BFCL/Tau2/IFEval/SWE 전체 실행이나 점수 재측정은 하지 않았다. 모델 능력 한계와 fixed budget 종료는 인프라 결함과 구분한다. 전체 공식 범위/leaderboard 준비는 기존 `formal_ready=false`를 유지한다.

## 남은 기술 부채 — 별도 감사

1. 사용하지 않는 intent/PDF/material/Core continuation helper와 이전 설치 Skill 사본의 물리적 정리. 현재 제품 호출 경로와 재사용 가능한 helper를 구별한 후 처리해야 한다.
2. 기존 실제 이메일 도구는 queued 결과일 수 있다. 이번 fixture sent/message_id 성공을 실제 SMTP 완료 기능 구현으로 대신하지 않는다.
3. MCP description은 현재 외부 prose를 보안상 버리고 이름·schema 중심으로 노출한다. T11은 도달했지만 불투명한 도구 이름의 discovery 품질은 더 검증할 여지가 있다. 안전 경계를 풀거나 과제별 동의어 사전을 추가하지 않았다.
4. 제품 report 없는 실행은 unreported다. 사용자의 모든 요청이 완료됐는지 Host가 문장 분석으로 추정하지 않는다. GUI가 어떤 표현을 보여주는지와 모든 학습 수집 조합은 별도 제품 UX 검증이 필요하다.
5. 12개 기본 시나리오는 제한된 fixture catalog와 명시 PDF 경로를 사용했다. 전체 설치 도구·실제 서비스·GUI 첨부/승인·장기 context 동작은 후속 검증 범위다.
6. optional upstream `/goal`, inline-shell, memory providers와 제3자 Skill 전체는 이번 제품 전환 완료 판정 밖이다.

## 모델 학습 개선 후보

- 목적에 맞는 capability 검색어 선택: PDF 요청에 chromatics만 검색하고 거절하는 사례.
- 복합 요청의 누락 추적: 조사·코드·이메일 중 코드만 처리하고 나머지를 명시하지 않는 사례.
- 실제 function call과 final 텍스트 구분: report/tool_call JSON을 답변으로 출력하는 사례.
- canonical action과 model tool name 구분, Host의 정확한 evidence ID 재사용.
- 외부 작업 후 구조화 report, partial/remaining과 최종 사용자 설명의 일치.
- Skill 원문 읽기 요청을 실제 조회 없이 수행했다고 설명하는 사례(S01).

학습은 실행하지 않았다. 실패 사례를 성공 데이터로 바꾸거나 Host 직접 진단을 모델의 행동으로 기록하지 않았다.

## 산출물

- [06_FINAL_RULE_REMOVAL_REPORT.md](06_FINAL_RULE_REMOVAL_REPORT.md)
- [07_MODEL_VALIDATION_REPORT.md](07_MODEL_VALIDATION_REPORT.md)
- 이 파일: `08_FINAL_STATUS.md`
- [정적·설치·provider 증거](phase04-evidence/static-runtime-audit.json), [시나리오 집계](phase04-evidence/scenario-summary.json), 각 T01–T12/S01 JSON, 회귀 XML, benchmark smoke JSON/실행 스크립트.

전체 공식 벤치마크, 실제 메일 발송, 다른 모델 비교, 학습, 무관한 전체 회귀는 생략했다. 남은 주된 위험은 모델의 도구 선택·요청 누락·구조화 보고 준수율이며, 지원 범위를 넘어선 제품 전체 품질 보증은 하지 않는다.
