# Wave 1.9 — Phase 02 Request & Tool Execution Report

작성일: 2026-12-03 (Asia/Seoul)

## 1. 결과와 Phase 03 진입 판정

**저장소 구현 기준으로 Phase 03 진입 가능. 실제 설치본 배포 및 모델 작업 성공률은 미검증이다.**

일반 자연어 요청이 GUI/Worker의 작업 분류·우회 실행을 거치지 않고 모델 입력으로 전달되도록 변경했다. 모델이 검색어와 인자를 정해 기존 discovery → exact binding → 승인/실행 → 구조화 결과 경로를 사용한다. Host의 자동 파일쓰기·누락 도구 실행·문장 기반 후속 턴을 제거했다. 기존 실행 증거 검증은 읽기 전용으로 유지했다.

Phase 03의 새로운 완료 프로토콜은 구현하지 않았다. 실제 LLM 추론, 전체 저장소 테스트, 공식 벤치마크, 학습은 실행하지 않았다. 이 보고서는 모델 품질이나 작업 성공률 향상을 주장하지 않는다.

## 2. 범위와 단계별 진행

Phase 01의 세 보고서와 시작 시 변경 내역을 기준으로 진행했다. 기존 미커밋 변경(benchmark, runtime profile, chat rendering, 오류 타입, 테스트 fixture 등)은 보존했다. 기존 분류 감사 전체를 반복하지 않았으며, 추가 발견은 `01_RULE_BASED_AUDIT.md` 끝에 기록했다.

| 단계 | 먼저 실패시킨 계약 | 최소 구현과 확인 |
|---|---|---|
| A. 도구 접근 | 요청 문구에 따른 표면 변화, 신규 기능 도달성, 최소 예산 | 안정적인 discovery와 call/alert/monitor 바인딩, 기존 승인/상태 검사 |
| B. 요청 전달 | ON/OFF/offline에서 우회 실행, 자동 context 조회 | 자연어 intercept 제거, 명시 첨부 준비·보안 pending 입력 유지 |
| C. 암묵 실행 | fence가 write plan을 만들고 검색 결과가 추가 read를 부르는 경우 | 파일쓰기/Host read 제거, 증거 검증 유지 |
| D. 완료/오류 | Gateway 상태 손실, GUI 검증 예외 및 후속 음성 차단 손실 | 상태 보존, 검증 후 저장, 예외 시 unverified, Core exact-name/final 계약 |
| E. 지침/잔여 경로 | inbox 무시, Worker memory 사전조회 | 고정 작업 지침 및 보조 폴더 분류 제거, 명시 조회로 전환 |

각 단계에서 관련 실패를 수정한 후 다음 단계로 진행했다. 최신 GUI 경계 보완도 실패하는 fixture 두 개를 먼저 확인했다. 사용자 프롬프트의 추론 금지가 일반 AGENTS의 local-model 검증 요구보다 구체적이므로 실제 모델 대신 mock/fixture를 사용했다.

## 3. 제거한 규칙과 개선 전후

| Phase 01 경로 | 변경 전 | 변경 후 |
|---|---|---|
| E01/E02 | classify/wants 계열에 따른 웹·위키·코드·대화·URL·폴더 선조회 | `_with_past_chats`는 준비된 요청을 그대로 전달. 명시 첨부 preview만 유지 |
| E01 추가 | Worker가 사용자 문장으로 memory 검색 후 메시지 주입 | 자동 recall 호출 제거. 모델의 명시 memory 도구 사용 |
| E03/E05/E07 | wiki/PDF/IDE/workspace/extension/learned skill 자연어 실행 | 각 기존 Native/Skill 도구를 모델이 선택. pending secret/dir만 예외 |
| E06/E08 | 고정창 상태·통화·알림 자연어 인터셉트 | monitor/call/alert 도구. 버튼, wake/echo, 긴급 중단 유지 |
| E09/E19 | 코드 펜스·이미지 경로로 파일 생성/IDE 쓰기 | `plan_local_file_writes`, local fallback, live-vibe 쓰기 및 image pipe 진입 제거 |
| E10 | 약속/완료/질문 문구로 GUI 후속 턴 생성 | followthrough/failover 호출·실행 메서드 제거 |
| E11 | 파일 검색/MCP 결과 뒤 Host가 누락 read 실행 | 모델이 호출한 도구만 실행. 필요한 증거가 없으면 기존 검증 실패 |
| E12 | 사용자 키워드에 맞는 도구 eager 노출 | `get_state`와 discovery의 안정적 표면. 나머지는 deferred, 신규 등록도 검색 가능 |
| E13 | diagram/shell 작업별 hint로 도구 결과 수정 | 제품 callback에서 두 nudge 연결 제거. 객관적 오류 예산 유지 |
| E14 | System/Memory/Skill의 사용자 표현→고정 도구/순서 | 기능·schema·권한·증거·불완전 문서 coverage 계약만 유지 |
| E15/E16 | Core가 답변 문구로 재개하거나 유사 이름을 실제 도구로 치환 | 정상 final은 종료. 잘못된 이름은 구조화 오류로 모델에 반환 |
| E18 | Iris-Light 특수 점수, 유사 폴더 첫 후보 자동 열기 | 일반 후보 반환. 모델이 경로를 선택해 명시적 열기 |
| E03 보완 | 명시 inbox를 무시하고 임베딩/보조모델로 폴더 분류 | 명시 경로 존중, 생략 시 inbox. 검색·임베딩 자체는 보존 |
| E22 | GUI 검증 전 기록, Gateway finished를 success로 통일 | 검증된 표시 저장, partial/unverified 보존 |

전체 schema를 매번 넣지 않는다. discovery 최소 예산조차 부족하면 명시적으로 실패하며 도구를 조용히 숨기지 않는다. tool_search는 모델이 입력한 query로 이름·설명·source metadata를 검색한다. 사용자 문장으로 권한을 만들거나 도구를 골라주지 않는다.

## 4. 대체 도구와 유지된 기능

- 위키/PDF: `wiki.import_content`, `wiki.import_pages`, `wiki.write_user_note`, `wiki.search`, 기존 PDF 작성·추출 도구. 문서 원본 파일 보존과 실제 저장 증거를 유지한다.
- 파일/IDE/작업공간: 기존 read/write/replace/run/open/workspace 도구와 `project.find_similar`. 승인, 경로 검증, readback, exit code를 유지한다.
- 설치/학습: `extension.install_github`, Skill discovery/view, `learning.list/run/start/stop`. 새 intent 모델이나 라우터는 없다.
- 신규 노출: `call.control(answer/reject/hang_up)`, `alert.control(read/repeat/silence)`, `monitor.status`, `monitor.refresh`. 통화는 기존 고위험 승인과 실제 ringing/in-call 상태를 확인한다. backend가 없으면 실패/사용 불가로 표시한다.
- 보안 입력: 모델이 시작한 설치의 pending 요청만 기존 입력 창에서 재개한다. session_id/request_id/project_root 유지, 다른 대화·유효하지 않은 입력의 모델 전달 방지, secret 표시 마스킹. API key를 모델에 요청하는 대체 경로를 만들지 않았다.
- 사용자 취소·긴급 stop·명시 UI 버튼/메뉴·clarify/승인 ticket·세션 격리·Native/MCP schema 검증·실행 기록·Artifact 참조·첨부 coverage·context 예산을 유지한다.
- 제품 tool_choice 기본 `auto` 및 명시적 사용자 설정을 유지한다. 작업별 required 전환은 추가하지 않았다.
- Agent OFF에서는 텍스트 대화/도구 사용 불가 계약을 전달하고 로컬 작업을 대신 수행하지 않는다. Agent 연결 실패는 기존 연결 오류 경로를 사용한다.

## 5. 변경 파일

| 책임 | 파일 |
|---|---|
| GUI 입력/완료 | `iris/ui/window/main_window.py` |
| Worker 입력 | `iris/ui/workers/iris_agent_workers.py`, `extension_install_worker.py` |
| Tool surface/Host | `iris/engine/tool_surface.py`, `_sidecar_main.py`, `runtime.py`, **신규** `completion_validation.py` |
| 도구 노출/등록 | `iris/infrastructure/speak_capability.py`, `iris/ui/control_actions/{chat,agent_turn,project,wiki}.py`, `action_catalog.json` |
| 읽기 전용 완료 검증 | `iris/runtime/turn_verify.py`, `iris/ui/chat/file_write_claim.py` |
| 설치/검색/위키 | `iris/system/github_extension_install.py`, `project_ops.py`, `iris/knowledge/wiki_filing.py` |
| 상태/지침 | `iris/system/native_gateway.py`, `iris_agent_memory_nudge.py` |
| Core | `vendor/iris-agent-core/agent/{turn_final_response,turn_tool_validation}.py`, `SOURCE_MANIFEST.json` |
| Skill 원본 | `integrations/hermes-skills/iris-control/{iris-work-start,iris-wiki}/SKILL.md` |
| 신규 회귀 | `tests/test_wave19_model_driven.py` (20개 계약, 매개변수 조합 포함) |
| 기존 검사 수정 | `test_wave17_adaptive_context`, `test_wave18_host_evidence`, `test_wave18_tool_surface_compact`, `test_wave19_hotfix_phase02`, `test_wave19_document_intelligence`, `test_wave19_final_recovery`, `test_wiki_original_forced`, `test_wiki_selected_model`, `test_gateway_execution_history`, `test_iris_engine_sidecar` |
| self-check/문서 | `_check_tool_surface`, `_check_turn_verify`, `_check_file_write_claim`, Phase 01 감사 보완, 이 보고서 |

위 표는 이번 작업의 변경을 설명한다. 작업 시작 전부터 수정되어 있던 파일을 이번 구현 성과로 합산하지 않는다.

## 6. 실제 런타임 반영 여부

- GUI/Sidecar의 저장소 원본과 vendor Core를 수정했다. 실행 중 GUI/Sidecar는 재시작하지 않았으므로 이미 import한 객체까지 반영되었다고 주장하지 않는다.
- 선택된 설치 Core는 `C:/Users/kwakm/.iris-light/agent/iris-agent.slot-fe0b0ccff366459b`다. 수정한 Core 두 파일이 vendor와 설치 슬롯에서 **서로 다름**을 hash 비교로 확인했다.
- 설치 슬롯·사용자 설정·사용자 Skill·설치 memory는 덮어쓰지 않았다. 설치 config의 명시적 `tool_choice=required`도 그대로다.
- Core fixture는 설치 Python의 dependency를 사용하되 `sys.path`의 vendor를 먼저 넣고 실제 import 파일 위치를 assert했다. 임시 HERMES_HOME에서 실행하며 모델 API를 호출하지 않는다.
- bundled SOURCE_MANIFEST의 등록 파일 19개에 대한 무결성 검사가 통과했다. 두 변경 Core 파일의 hash를 갱신했다. 이는 전체 설치본 검증이나 모델 검증을 대체하지 않는다.
- 정상 Core 설치/전환 과정의 실제 모델 검증 단계를 우회하지 않았다. 해당 절차의 실제 추론은 이번 프롬프트에서 금지했으므로, **배포·재시작·실모델 smoke test는 미수행**이다. 설치된 Skill/Memory 지침 동기화도 후속 정상 반영 때 확인해야 한다.

## 7. 검증 결과

실제 모델 대신 Mock/Fixture Model 및 scripted localhost provider를 사용했다. fixture provider는 고정 응답을 돌려주는 서버이며 LLM 서버가 아니다.

| 확인 | 결과 |
|---|---|
| 최종 관련 18개 테스트 파일 통합 실행 | **232 passed, 1 live deselected, 2 subtests passed** — 75.46초 |
| 신규 model-driven 계약 | 위 통합 결과에 20개 계약 포함: request/discovery, 승인·상태, Host read/fence 차단, wiki 경로, pending secret 격리, GUI 검증·기록 |
| Core exact-name 및 final-stop | vendor 실제 함수를 사용한 fixture 통과. 오타 도구명을 실행하지 않고 오류 반환; 약속/질문/완료 문구가 추가 user 턴을 생성하지 않음 |
| Self-check | tool_surface OK, turn_verify OK, file_write_claim 13 tests OK |
| 정적 검사 | 변경 Python AST parse, Worker recall 호출 없음, 제거한 실행 경로 참조 확인, bundled manifest 무결성 및 git diff whitespace 검사 통과 |

최종 실행 파일은 `test_wave19_model_driven`, `test_iris_engine_sidecar`, `test_wave18_host_evidence`, `test_wave18_tool_surface_compact`, `test_wave19_hotfix_phase02`, `test_wave19_document_intelligence`, `test_wiki_selected_model`, `test_gateway_execution_history`, `test_unified_approval_contract`, `test_iris_engine_agent_loop`, `test_execution_capture_v2`, `test_chat_scroll`, `test_past_chats`, `test_wiki_batch_save`, `test_wave17_adaptive_context`, `test_wave17_memory`, `test_wiki_original_forced`, `test_wave19_final_recovery`다. 모두 `tests/` 아래 `.py` 파일이며 명령 옵션은 `python -X utf8 -m pytest <위 파일들> -q -m 'not live' --tb=short`였다.

중간 실행에서 기존 자동 도구 노출·로컬 wiki 저장·작업별 지침을 기대하던 테스트가 실패했다. 새 계약에 맞게 수정했고, describe fixture의 잘못된 인자도 바로잡았다. 최종 묶음에는 해결되지 않은 실패가 없다. 전체 저장소 테스트는 실행하지 않았다. 중간 실행에서 관측한 기존 datetime deprecation warning 2개는 이번 범위 밖이다.

## 8. 최종 감사: Phase 03으로 넘길 잔여 작업

1. **완료 의미 판단 → 구조화 상태:** `completion_validation.py`의 `_explicit_completion_requirement`, `_missing_completion_evidence`, `_restore_grounded_hyphens`는 요청 문장·정확한 출력·기대 action을 검사한다. 현재 실행/재시도 권한은 없다. 파일 쓰기 작업을 보수적으로 partial 처리하는 Runtime 정책도 남아 있다. Phase 03에서 기대 상태와 증거를 구조화해 교체할 대상이다.
2. **GUI 완료 문구 검증:** `turn_verify`, `file_write_claim`, `tool_force`의 file goal/claim 규칙은 표시·거짓 성공 차단에만 사용한다. 현 `tool_written` 등 레거시 UI 증거 상태의 의미는 구조화된 완료 계약과 함께 정리해야 한다. pending clarify 처리와 stop/evidence gates를 제거해 이 과정을 우회해서는 안 된다.
3. **Core stop/protocol 복구:** empty/think-only, length, dropped-tool-call mismatch, 반복 출력 보호, stop gates는 유지했다. 작업 의미에 따른 도구 선택은 제거했지만 구조적 프로토콜 복구와 검증 gate는 이후 계약 검토 대상이다.
4. **비활성 레거시:** answer_grounding 분류 함수, material_excerpt의 자동 읽기 predicate, voice matcher, name_plan, diagram/shell nudge 등 일부 모듈과 standalone self-check는 남아 있다. 이번 제품 요청/Sidecar 경로에서 호출하지 않는다. 별도 전면 파일 삭제를 하지 않았으며, 다시 연결하지 않아야 한다.
5. **별도 입구:** upstream CLI/Gateway의 명시 `/goal`, opt-in Skill inline shell, 미설정 hook/plugin 조합은 Phase 01에서 제품 입구와 구별한 범위다. 새 제품 완료 프로토콜로 가져오거나 검증 완료로 취급하지 않는다.
6. **기록 표현:** Gateway/GUI 성공 승격은 수정했지만 원시 모델 출력·Host 표시 변환의 완전한 별도 provenance schema는 새로 구현하지 않았다. 기존 이벤트·Artifact 증거를 유지하며 Phase 03의 완료 상태와 연계한다.
7. **운영 반영과 품질:** 정상 설치본 업데이트, 재시작, 실제 Native/MCP 외부 서비스 및 통화 장치 동작, 모델의 도구 발견/질문/종료 판단과 작업 성공률은 미검증이다. 후속 검증에서 승인·취소·중복 부작용·첨부 coverage까지 확인해야 한다.

새 의도 분류기, 학습 시스템, 병렬 실행 구조, 컨텍스트 엔진, 승인 시스템, IDE UI 또는 Phase 03 완료 프로토콜은 추가하지 않았다.
