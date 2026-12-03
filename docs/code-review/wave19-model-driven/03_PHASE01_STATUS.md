# Wave 1.9 Phase 01 — Status

기준일: 2026-12-03 (Asia/Seoul). HEAD: 047b9c9b3e8f7df5c1e315adb8b91524f5c95810.

## 1. 판정

**Phase01의 확인된 제품 실행 경로에 대한 정적 감사 및 마이그레이션 설계는 완료했다. Phase02 진입은 가능하다.** 단, 이는 아래 도구 보완을 먼저 수행하는 순서의 진입 판정이며, 규칙 제거·제품 준비·벤치마크 개선이 완료됐다는 판정이 아니다. Phase02 코드는 작성하지 않았다.

진입 근거:

- 우선 23개 모듈을 모두 검토하고 GUI/voice/Sidecar/Core/Native Gateway/benchmark의 호출 및 활성 조건을 연결했다.
- 제거할 의미 판단/암묵실행과 유지할 검증/파싱을 항목별로 구분했다.
- 살아 있는 기능의 대체 도구를 기존 registry에서 확인했다. 부족한 call/alert/monitor 기능은 기존 handler·상태검사를 기존 control registry에 노출하는 방식으로 설계했다.
- Host Evidence, 승인, schema/args/path, 실행환경, 세션/취소, context/KV/FA, 지연 schema, 기록/학습/UI를 보존할 경계와 검증 계획이 있다.
- 모델 추론이나 신규 intent classifier 없이 정적 조사와 설계만으로 위 결정을 내렸다.

“전수 완료”의 범위를 **현재 확인된 제품 진입점 및 원장에 기재한 조건부 Core 경로**로 한정한다. 모든 가능한 외부 서버·미설치 플러그인·제3자 스크립트의 동작까지 무규칙임을 증명하지 않았다. 검색 적중 파일 수를 사람이 모두 검토한 규칙 수로 제시하지 않는다.

## 2. 산출물과 집계

- [01_RULE_BASED_AUDIT.md](01_RULE_BASED_AUDIT.md): 72개 R 항목, 47개 Python 파일, 중복 제거 185개 함수, 214개 설명 조건, AST 판단식 967개/AND·OR leaf 1,442개, 직접 정적 호출 259개(제품)/372개(테스트·self-check·과거 측정), 실행 경로 25개, M 지침 항목 5개.
- [02_MIGRATION_DESIGN.md](02_MIGRATION_DESIGN.md): 기존 구성요소 재사용, 전후 흐름, 도구 커버리지, Phase02-A~E와 Phase03 순서, 보존 계약, 최소 필수 회귀 계획.
- 이 파일: 런타임 차이, 미확인, 제한, 진입 및 잔여 작업.

R 항목 분류: Semantic Decision 30, Implicit Execution 10, Deterministic Validation 17, Technical Parsing 8, Legacy/Unreachable 7. 의미/암묵실행 **40개 묶음이 이관 대상**이다. 혼합 항목에서는 안전/파싱 부분을 유지한다. 72를 개별 정규식 수나 삭제할 함수 수로 읽지 않는다.

활성 분포: 활성 50, 조건부 15(일반 13+Core Gateway 1+Core CLI/Gateway 1), 레거시 5, 레거시와 살아 있는 gate/파싱이 섞인 항목 2. 함수별/호출별 집계의 자세한 정의와 전체 목록은 감사 보고서에 있다.

## 3. 조사 범위별 상태

| 영역 | 정적 조사 상태 | 확인된 사실 |
|---|---|---|
| 앱/GUI/IDE | 완료 | entry, ON/OFF/offline, foreground/away, IDE control, 설치 소스 비교 |
| Dispatcher | 완료 | session queue/동시성; 자체 의미 router 아님 |
| Voice/STT | 완료 | rules flag, 상태별 fuzzy intent, echo/wake/stop 순서, TTS 별도 |
| Core/Sidecar/Overlay | 완료 | active slot과 버전/해시, loop continuation/name repair/stop gate/skill preprocess |
| Native/MCP | 완료 | trusted binding, schema drift, approval/UI, cancel, source/scope, native gateway |
| Registry/Discovery | 완료 | 요청문장 기반 선별 vs 명시 query 검색, bridge budget 문제 |
| Skill/Learning | 완료(제품 경로) | matcher와 명시 list/get/run, 승인, 기록/학습 분리, 설치 skill 텍스트 확인 |
| System/Soul/Memory | 완료(적용 조건 포함) | SOUL 일치, v45, memory skip, compact prompt override, tool description |
| 완료/복구 | 완료 | Host mandatory action, synthetic read, fence write, UI verify, followthrough |
| Benchmark | 완료(실행 경로 분석) | raw/iris 구별, GUI/Host wrapper 미경유, 공유되는 Sidecar/Core 개입 |
| 실행기록/학습수집 | 완료(정적) | history/artifacts/trajectory flags, GUI/Gateway status 차이; 자동학습을 추정하지 않음 |

“완료”는 정적 호출/설계 검토가 끝났다는 의미이며 실제 동작 검증의 통과를 뜻하지 않는다.

## 4. 실제 런타임과 저장소 차이

**Core 코드 차이는 발견되지 않았다.** active slot의 추적 파일 2,901개가 vendor/iris-agent-core와 동일했다. 선택 슬롯과 실행 명령도 일치했다. tool_choice overlay 세 사본의 hash도 동일하다. IDE의 추적 48개 파일 및 lib JavaScript 33개도 동일하다. SOUL과 추적 control Skill 12개 역시 일치한다.

그러나 다음은 서로 다른 상태다.

- GUI/제품 Sidecar는 저장소 작업 트리에서 실행되고 Core는 설치 슬롯에서 import된다. 작업 트리의 미커밋 변경은 HEAD와 다르다.
- 설정·memory v45·변환된 iris-agent Skill·추가 사용자 Skill은 설치 home 상태다. 저장소 Core가 같아도 prompt/config가 같다는 의미는 아니다.
- agent.tool_choice는 설치 config에서 required이고 Core 기본은 auto다.
- memory 파일 존재와 Sidecar memory 사용은 다르다. 현재 Sidecar는 skip_memory=True다.
- 설치 config 기본 모델은 관측된 별도 llama-server 프로세스의 모델 선택을 증명하지 않는다. 실제 turn별 effective model을 새 추론 없이 확정하지 않았다.
- Python 프로세스가 이미 import한 객체가 이후 변경된 디스크와 일치하는지는 메모리 검사/재시작 없이 알 수 없다. 이 감사는 프로세스를 재시작하지 않았다.
- IDE dependency 전체, 외부 MCP server 내부 구현은 동일성 비교 대상이 아니다.

이 차이를 확인하지 않은 채 “실제 실행중인 프로그램 전체가 HEAD와 동일”이라고 선언하지 않는다.

## 5. 미확인 및 제한

| 미확인 | 이유 | 후속 확인 위치/영향 |
|---|---|---|
| 각 자연어 예제의 실제 발동/오분류 빈도 | 추론 금지 및 정적 Phase | Phase02 focused fake tests 후 승인 범위 local-model turn |
| 실행 중 GUI의 메모리상 enabled/online/설정 및 Core 로드 함수 | 디스크/프로세스 명령만 읽음 | 다음 정상 실행에서 effective config/versions trace; 상태행렬로 이미 설계 분리 |
| 외부 MCP 서버 내부 의미규칙 | IRIS는 등록 schema/권한/결과의 경계만 소유 | 해당 서버를 변경하는 별도 범위에서 검사. IRIS의 자동 server/tool 선택은 이번 범위에서 제거 |
| 설치 Skill의 외부 스크립트·서비스 전체 | 93개 SKILL.md 텍스트/제품 loader를 확인했으며 모든 제3자 실행물을 실행/심층감사하지 않음 | 실제 제품 지원 대상의 명시 tool/skill 경계 검증; 소유권 확인 없이 사용자 파일 덮어쓰기 금지 |
| Qt callback·동적 method install의 모든 호출 지점 개수 | 정적 AST 해석의 한계 | 직접 호출 수는 하한, 수동 E 경로로 주요 활성관계 보완. 숫자를 전체상한으로 사용 금지 |
| 모든 optional upstream plugin/hook 조합 | 현재 IRIS native gateway/Sidecar와 별개이고 미설정 조합 존재 | Phase03에서 지원할 입구를 확정한 뒤 같은 계약 적용 |
| 모델품질·최종 task completeness·공식점수 | 추론/벤치마크 금지 | 이번 보고서에서 결과를 추정하거나 개선을 주장하지 않음 |

위 미확인은 기존 제품의 제거/유지 범위와 대체 실행 의존관계를 정하는 데 필수적인 빈 도구를 숨기는 용도로 사용하지 않았다. 빈 도구는 아래 진입 선행조건에 명시했다.

## 6. Phase02 선행조건 및 잔여 작업

다음은 **미구현 작업**이다.

1. 기존 call/alert/monitor handler를 명시적 tool로 제공하고 state/approval/cancel 계약을 검증한다. 이 기능을 노출하기 전 해당 NL intercept를 지우지 않는다.
2. semantic-neutral discovery의 최소 예산과 deferred tool 도달성을 먼저 보장한다.
3. 자동 wiki/PDF/Skill/voice/fence write/Host read 제거를 단계별로 수행한다.
4. semantic mandatory-action/final/followthrough/Core ack 복구를 typed evidence 및 주모델 진행으로 이전한다.
5. fuzzy tool-name 실행, wiki 명시 inbox 무시, GUI 기록 순서, NativeGateway partial→success 손실을 수정한다.
6. overlay/Skill/catalog/memory의 생성·설치·동기화 원본과 기록 provenance를 정렬한다.
7. 마지막에 legacy 정리 및 Phase03의 지원 대상 entry/평가를 진행한다.

각 단계는 실패 계약부터 시작한다. 관련 Iris core checks 및 runtime 변경 시 실제 local-model turn은 **향후 구현 단계의 요구사항**이며 이번 Phase의 금지사항을 대체하지 않는다. 새로운 intent router나 보조 의도분류 모델로 임시 대체하지 않는다.

## 7. 수행한 검증과 수행하지 않은 검증

수행: Git 상태/HEAD/관련 diff 읽기, 원본·설치 파일 byte/hash 비교, 프로세스 명령 및 allowlisted 설정, read-only SQLite preferences, AST 함수/조건/호출 집계, 문서 내 파일·행·함수 참조/집계/필수 모듈/산출물/사용자 변경 보존 확인.

미수행: 실제 모델 추론, 모델 생성/서버 시작·재시작, 전체 또는 focused 제품 테스트, 공식/비공식 모델 벤치마크, 학습, 제품 코드 수정. 기존에 실행중이던 모델/서버를 관측한 것을 감사가 실행한 실험으로 보고하지 않는다. 기존 보고서의 test pass/실제 PDF 실패는 역사적 근거이며 이번 검증 결과가 아니다.

문서 검증 결과: 우선 모듈 23/23 포함, R 항목 72개 및 C 조건 214개 일치, 함수 정의행 185개 대조 완료, 링크 1,377개와 소스 행 참조 1,290개 유효, AST 파싱 오류 0, trailing whitespace 0. 과거 hotfix의 measure.py 호출 1개는 제품 호출에서 제외하여 검증 코드 쪽에 포함했다.

시작 시 사용자 수정 파일 11개의 SHA-256은 종료 전 비교에서 모두 동일했다. 조사 중 별도 변경으로 나타난 iris/benchmark/runner.py, iris/benchmark/swe_adapter.py, docs/code-review/wave19-revalidation/, tests/test_wave19_revalidation.py도 수정하거나 되돌리지 않았다. 이번 작업이 저장소에 추가한 산출물은 wave19-model-driven 디렉터리의 보고서 3개다. 커밋·설치·재시작은 하지 않았다.

## 8. 최종 잔여 위험

문장기반 편의기능을 없애면 도구선택 품질이 모델에 드러난다. 이를 다시 regex로 숨기지 않고 명확한 capability/schema와 실제 결과, 정상적인 모델 loop로 해결한다. Phase02 진입 가능은 구현 후 회귀·추론·평가의 통과나 제품 출시 가능을 뜻하지 않는다.
