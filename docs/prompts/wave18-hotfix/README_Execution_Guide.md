# IRIS Wave 1.8 Hotfix — Cursor 실행 가이드

이 패키지에는 실제 프롬프트 8개(00~07)와 이 실행 가이드 1개가 있다. 이전 두 장문의 프롬프트를 단계별로 재배치했다. 원문과 글자 단위로 동일하지는 않지만 기존 HF-00~07, RV-00~07의 기능/테스트/금지/판정/산출물 요구사항을 유지한다. 세션 간 handoff와 장시간 독립 검증 체크포인트를 추가했다.

## 1. 준비
ZIP을 풀어 IRIS 저장소 내부의 별도 폴더(예: `docs/prompts/wave18-hotfix/`)에 00~07 및 가이드를 복사한다. 기존 파일을 덮어쓰지 않는다. 기존 `AGENTS.md`와 Cursor rules는 유지한다. Cursor에서 IRIS repository root를 열고 작업 트리와 기존 미커밋 변경을 보존한다. 이 프롬프트들은 커밋/push 권한을 부여하지 않는다. 저장소 변경은 실제 구현 에이전트가 수행한다.

## 2. 실행 순서
| 순서 | 파일 | 권장 모드 | 종료 기준 |
|---|---|---|---|
| 00 | 00_MASTER_Common_Contract.md | Plan | 계획 수립/저장, 공통 계약 고정; 코드 수정 안 함 |
| 01 | 01_HF_Baseline_And_Environment.md | Agent | 기준선, 3모델 preflight, pytest 환경, handoff |
| 02 | 02_HF_Lifecycle_Repair.md | Debug → Agent | Qt/종료 충돌 수정 및 반복 검사, handoff |
| 03 | 03_HF_Context_And_Provider.md | Agent (필요 시 짧은 Plan) | 실효 context와 provider 계약, handoff |
| 04 | 04_HF_Agent_Reliability.md | Plan → Agent | Todo/Skill/Mixed/Delegate/Evidence 결함, 대조 실험 |
| 05 | 05_HF_Hermes_Parity.md | Agent | 202행 정합/필수 evidence/legacy, handoff |
| 06 | 06_HF_Product_Regression.md | Agent | 전체 자체 회귀, 구현 최종 지문 및 handoff |
| 07 | 07_RV_Independent_Recertification.md | 새로운 Agent | 독립 A/B/C 검증, 15 Gate, GO/NO-GO |

Cursor 버전·설정에 따라 모드 이름과 UI가 다를 수 있다. Debug가 없다면 Agent에서 계측→재현→수정 순서를 지킨다. Plan이 없다면 Ask/Agent에 읽기 전용 계획을 요구한다. Plan 종료 후 전체 01~06 자동 실행을 누르지 말고 단계별 수행한다.

## 3. 복사해서 쓰는 실행 문장
### 최초 Plan Mode (00)
> `docs/prompts/wave18-hotfix/00_MASTER_Common_Contract.md` 및 같은 폴더 01~07을 읽어. 00의 M6 지시에 따라 전체 실행 계획만 작성하고 `docs/code-review/wave18-hotfix-execution-plan.md`에 저장할 계획을 세워. 프로덕션 수정 및 테스트는 시작하지 마.

Plan 저장 기능이 없으면 계획 내용을 확인한 뒤 Agent에 해당 계획/고정 검증 계약 문서 저장만 요청한다. 그 후 새 채팅으로 01을 실행한다.

### 각 구현 단계 (01~06, 새 채팅 권장)
> `docs/prompts/wave18-hotfix/00_MASTER_Common_Contract.md`, 저장된 실행 계획, 직전 단계의 handoff 및 현재 tracker를 읽고, `docs/prompts/wave18-hotfix/0X_HF_....md`의 해당 단계만 수행해. 실제 코드 수정 및 요구된 검증을 하고 결과/실패/증거/source fingerprint/다음 handoff를 저장해. 다음 단계는 자동 실행하지 마.

0X_HF_....md를 실제 파일명으로 교체한다. Cursor @Files 또는 파일 선택 UI로 실제 파일을 참조해도 된다. 01은 직전 handoff 없음. 02 Debug는 실제 증거 수집 후 Agent로 전환; 04 Plan은 해당 단계 변경 계획 확인 후 Agent로 전환. 이전 단계가 BLOCKED이면 의존성 해결 또는 독립 작업 진행 여부를 확인한다.

### 독립 최종 테스트 (07)
> 새 Agent 세션에서 `docs/prompts/wave18-hotfix/00_MASTER_Common_Contract.md`, `07_RV_Independent_Recertification.md`, 고정 verification contract와 06 최종 handoff를 읽어. 구현 성공 주장을 독립 검증하고 RV-00~07을 순차 실행해. 프로덕션 결함은 수정하지 말고 담당 단계로 반환하며 최종 GO/NO-GO를 근거와 함께 보고해.

07도 길 수 있으므로 RV 하위 단계별 progress를 저장하고 Context가 부족하면 새 독립 검증 세션에서 동일 fingerprint로 이어간다. 07을 실행했다고 자동 GO가 아니다. NO-GO이면 해당 결함만 담당 구현 단계에서 수정하고 새 fingerprint에서 영향을 받는 검사 및 최종 인증을 재실행한다. 조건부 GO는 명시적 사용자 승인 필요.

## 4. 이전 두 프롬프트 대응표
| 원래 구간 | 새 파일 | 유지한 핵심 |
|---|---|---|
| HF-00 Mission/Master/Three-Track | 00 | 범위, 기존 기능, 금지, 3 Track, 모델한계 6조건, evidence, Gate |
| HF-01 Baseline/RCA | 01 + 02~04 | 9개 기존 결함 ID, 원인 분류/재현, 환경/로그 |
| HF-02 Environment/Models | 01 + 00 | Control 및 L/C/F, preflight, 합성 데이터, matched/native 비교, pytest TTS |
| HF-03 Lifecycle | 02 | SIP/Routine/Delegate crash, 반복 10회, 종료·취소 |
| HF-04 Context/Provider | 03 | 64000/4096, UI/실측, adapter/오류, capability |
| HF-05 Reliability | 04 | Todo, Skill, Mixed, Delegate, Completion/Recovery, 대조 실험 |
| HF-06 Hermes Parity | 05 | 202행, disposition/status, Kanban/T18, legacy/권한 |
| HF-07 Regression/Handoff | 06 + 00 | 전체 pytest/FPR, L1~L7, 설치, 증거 및 구현 handoff |
| RV-00 Baseline/Contract | 07 RV-00 + 00 | 독립성, source fingerprint, 상태/금지 |
| RV-01 Deterministic | 07 RV-01 | 실제 전체 제품 경로, 정상/negative, 안전 기준 |
| RV-02 Multi-model | 07 RV-02 + 00 | 모델 3종, preflight, 반복/지표, 원인 판정 |
| RV-03 Lifecycle/Context/Product | 07 RV-03 | 반복 종료, 실효 context, 실제 GUI/voice/docs |
| RV-04 Parity/Security | 07 RV-04 | matrix, 독립성, 권한/보안 |
| RV-05 Regression/Install | 07 RV-05 | pytest, 36건, FPR/NIP, MCP, clean OS/data |
| RV-06 Gate Certification | 07 RV-06 | 15 Gate, 개발/배포 분리, 9 결함, GO/NO-GO |
| RV-07 Reconciliation | 07 RV-07 | Wave2/3 범위 유지, 증거/최종 보고 |

## 5. 주의
- Cursor 자체 코딩 모델은 사용자가 선택한다. 세 개 비교 모델은 IRIS 내부 테스트 대상이며 Cursor의 코딩 모델과 별개다.
- NVIDIA 모델 ID와 API 접근은 실행 시점에 preflight로 확인. 무료 한도/승인 범위 불명확하면 실제 호출 전 승인 필요. 선택형 모델 불가만으로 Wave2 차단 금지.
- 클린 Windows가 기존 필수 개발 Gate라면 사용자 승인 없이 배포 전용으로 낮추지 않는다. 기존 정상 제품 증거를 약화시키지 않는다.
- 모델 지능과 IRIS 정확성 분리는 인증 기준의 명시적 변경이다. 첫 단계 전에 승인된 Master를 고정한다. 10/10 목표는 유지하되 실제 모델 실패를 그 자체만으로 NO-GO 처리하지 않는다. 필수 모델 연동 증거 및 안전성은 여전히 필수.
