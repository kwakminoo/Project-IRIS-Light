# Wave 1.9 — Phase 03 Structured Completion & Execution Evidence

작성일: 2026-12-03 (Asia/Seoul)

## 1. 결과 및 적용 범위

저장소의 제품 Engine → Native/MCP → Worker/GUI·Native Gateway 경로에 구조화된 완료 계약을 적용했다. 자연어 완료·약속·질문 문구, 요청 키워드, 진행 로그의 `ok`로 실행 성공이나 후속 실행을 결정하지 않는다. 모델이 작업 상태를 보고하고 Host가 실제 실행 기록을 검증한다.

Phase 01의 감사/설계/상태 보고서와 [Phase 02 실행 보고서](04_REQUEST_AND_EXECUTION_REPORT.md), 특히 §8의 완료 검증·GUI·기록·레거시 이관 항목을 기준으로 구현했다. 작업 시작 시 존재했던 다른 미커밋 변경을 되돌리지 않았다. 이 보고서의 검증은 Fixture/Mock 및 고정 응답 localhost provider 대상이다. 실제 모델 추론, 전체 저장소 테스트, 학습, Phase 04 검증을 실행하지 않았다.

**실제 모델의 상태 보고 능력과 도구 선택 능력은 아직 검증되지 않았다. 설치본 배포·재시작도 수행하지 않았다.**

## 2. 단계와 실패 우선 검증

| 단계 | 먼저 관측한 실패 | 구현과 종료 검사 |
|---|---|---|
| A. 프로토콜·실행 증거 | 구조화 검증 함수 부재, 중첩 schema의 enum/필수 필드/배열 제한 미검증 | 기존 `todo_list`의 report 확장, 실제 결과/식별자 검증. 관련 승인·취소·Core fixture 포함 49 passed |
| B. UI·기록 | UI가 문구를 해석하고 `project.write_file ok`를 성공으로 계산, 저장소의 새 상태 거부 | 문구 독립 표시, Worker/Gateway 전달, 기록 상태 확장. 관련 72 passed |
| C. 레거시·최종 감사 | 제거 대상 함수가 여전히 출하됨, 부분 Wiki batch가 성공으로 검증됨, 후속 실패 호출 뒤 이전 보고가 유효함 | 미사용 분류·복구 삭제, batch 결과 확인, 후속 호출 시 보고 무효화, 여러 작업에 동일 증거 중복 사용 거부. 각각 실패 재현 후 수정·재검사 |

중간 결과 수는 별도 실행의 수이며 합산한 고유 테스트 수가 아니다. 기존 AGENTS의 실모델 turn 요구보다 이번 요청의 실모델 추론 금지를 우선했다.

## 3. 기존 문제와 제거한 규칙

- `completion_validation`은 사용자 문장을 정규식으로 해석하여 shell/read/MCP/파일/skill 필수 작업을 만들고 답변 문자열에 값이 있는지 검사했다. 모델 원문의 하이픈까지 고쳤다. 이제 요청과 답변 문장은 검증 입력이 아니다.
- `turn_verify`, `file_write_claim`, `tool_force`의 생성/실행/완료 문구 판단, `tool_intent_utterance`, `side_effect_goal`을 제거했다. 코드 펜스는 파일 생성·실행 증거가 아니다.
- `turn_followthrough`, `wiki_claim`, `name_plan`, diagram/shell nudge와 해당 nudge 전용 self-check를 제거했다. `decide_followthrough`, `_claims_done`, `_promises_more`, `_asks_choice`, `wiki_work_goal`, `relocate_goal`이 남지 않는다.
- 진행 문자열을 성공 수로 바꾸던 코드와 `note_wiki_tool`의 `ok` 기반 상태 변경을 제거했다. exit tool 이름과 JSON payload 해석은 기술적 파싱으로 유지했다.
- 미사용 `wiki_turn` 및 GUI의 비연결 import 시작/완료 경로, `wiki_command`의 자연어 parser, `wiki_save_intent`의 작업/재첨부 의도 판정, `answer_grounding`의 intent classifier, `turn_should_read_materials`를 정리했다.
- 명시 Wiki 도구/Worker가 사용하는 `WikiCommand`, 실제 파일·PDF/원본 보존·코드 펜스·URL/경로 파싱, 실제 image-code 도구의 추출 기능은 유지했다. 텍스트 보고만으로 image pipe를 시작하는 경로는 제거했다.
- 사라진 분류·자동 실행 동작만 검증하던 테스트는 제거하거나 새 계약으로 이관했다. 파일 존재/내용 불일치, 원본 보존, batch 일부 실패, 승인, 세션, 취소 검사는 보존했다. 실패를 숨기기 위한 skip은 추가하지 않았다.

`완료했습니다`, `생성했습니다`, `저장했습니다`, `작성했습니다`, `계속할까요`, `이어서 진행하겠습니다`는 그대로 출력할 수 있다. 문구 자체가 성공 배지나 추가 실행의 근거가 되지는 않는다.

## 4. 변경된 완료 프로토콜

기존 `todo_list` → `todo.manage`에 `operation=report`를 추가했다. 제품 Engine이 현재 turn의 실행 증거를 가지고 처리하는 operation이며, 임의의 UI/Control 호출은 이 증거 권한을 얻지 않는다. Todo의 기존 list/upsert/complete/token 검증은 그대로다. 별도 상태 DB·Planner·분류 모델·추가 검증 LLM을 만들지 않았다. 중첩 schema는 이미 설치되어 MCP에서 사용하는 `jsonschema`로 검사한다.

```json
{
  "operation": "report",
  "report": {
    "scope": "모델이 이해한 요청 범위",
    "status": "partial",
    "remaining": ["검증 명령 실행"],
    "needs_user_input": false,
    "tasks": [
      {
        "id": "write",
        "description": "파일 작성",
        "status": "completed",
        "external": true,
        "action": "project.write_file",
        "evidence": [
          {"execution_id": "Host 결과의 값", "tool_call_id": "실제 호출 ID", "request_id": "실제 요청 ID"}
        ]
      }
    ]
  }
}
```

- 전체 및 작업별 의미 상태: `completed`, `partial`, `failed`, `blocked`, `cancelled`, `needs_user_input`.
- `scope`, 작업별 description/status, `remaining`, 입력 필요 여부, 선택적 `detail`로 완료/실패/차단 사유를 표현한다.
- 외부 실행 작업은 canonical action과 실제 결과의 `host_evidence` 참조를 보고한다. 모델이 만든 참조나 action·세션·turn이 다른 참조는 거부한다. 같은 실행 참조를 여러 작업에 중복 계산하지 않는다. 하나의 batch 호출은 그 결과 전체를 한 작업으로 보고한다.
- 설명·예시·초안 같은 비실행 작업은 `external=false`, 빈 action/evidence로 표현할 수 있다. 일반 대화에는 report 호출이나 계획 JSON을 강제하지 않는다.
- report는 최종 도구 작업 후 제출한다. 그 뒤 다른 도구 요청이 오면 이전 보고를 무효화한다. 실패한 후속 호출도 예외가 아니다.
- report 결과는 `model_status`, `verification_status`, `verified_completed`, 작업별 검증 결과와 `errors`를 담는다. 누락·위조·실패는 기존 tool result를 통해 모델에 반환된다. 재시도·수정·다른 도구·질문·중단·부분 완료는 모델이 선택한다.
- Final은 마지막 유효 보고를 현재 증거로 다시 검사한다. report가 없으면 `verification_status=unreported`, `verified_completed=false`; 자연어 답변 자체는 보존한다.

`TurnFinished`의 `model_report`와 `host_validation`을 분리했다. `completion_status`는 전달/기록용 상태다. `completed`라는 모델 상태만으로 Host 검증 완료를 뜻하지 않는다. `verified_completed=true`도 **보고된 작업의 모델 완료 선언 + 해당 실행 증거의 유효성**이며, Host가 사용자 요구의 의미적 완전성을 독립 판정했다는 뜻이 아니다. 일부 작업 성공은 `partial`을 `completed`로 승격하지 않는다. 남은 작업/입력 필요/미완료 하위 작업과 completed가 충돌하면 검증 실패다.

## 5. Host Evidence와 보안 보존

| 경계 | 검증/보존 내용 |
|---|---|
| 실제 호출 | Native bridge의 실제 요청만 내부 evidence 목록에 기록. request/call/execution ID, session/turn, canonical action, schema fingerprint 연결 |
| 인자·도구 | trusted binding, exact action, schema fingerprint, 인자 schema, trust-field 제거, 중복 call ID 차단 유지. Native 호출 전 중첩 schema 검사도 적용 |
| 승인 | 기존 ActionRegistry·ExecutionPolicy·승인 원장·MCP 승인 경로 유지. report는 어떤 외부 작업도 실행하거나 승인하지 않음. 승인 결과/요청 ID는 실제 tool result 기록에 유지 |
| 실제 결과 | boolean `ok`, typed status/action/source, 내부 실패 상태를 확인. 진행 로그 문자열은 입력으로 사용하지 않음 |
| 파일 | handler의 기존 경로 권한·쓰기·readback 보존. 파일 존재와 content_match 검사, `project.write_file`은 실제 UTF-8 내용을 인자와 재대조. PDF 검증 유지. editor 실패를 전체 도구 성공으로 승격하지 않음 |
| 프로세스 | 정수 종료 코드 0, timeout 여부, shell 명령 인자와 반환 명령 일치. 실행 중·exit code 없음·실패는 검증 완료가 아님 |
| MCP | 기존 manager의 schema/승인/scope 검사 후 typed result/source와 `isError` 확인 |
| 이메일 | `queued=true`만으로 발송 완료 인정하지 않음. `sent=true`와 provider message_id가 있어야 발송 증거로 인정 |
| 복합 결과 | `wiki.import_pages`의 failed 건수가 0이 아니면 전체 호출 완료 검증 거부. 원본 items·성공/실패 정보는 보존 |
| 증거 전달 | Artifact 축약 및 Sidecar context 축약에도 host_evidence 참조를 유지. 원래 상세 결과/Artifact 저장 구조 유지 |
| 제어 | 취소·timeout·context/generation 한도·중복 호출 차단·Core 반복 오류/length 보호 유지. Host 추가 read/write/후속 사용자 턴 생성 없음 |

검증은 현재 runtime turn의 내부 증거 목록을 사용한다. 이 목록은 모델 인자로 받지 않는다. 다른 turn의 참조도 자동 재사용하지 않는 보수적 범위다. 기존 session Todo의 완료 원장/소비 토큰 동작은 별도로 유지했다.

## 6. 실행 기록 및 학습 경계

기존 ExecutionHistory/ExecutionStore/ResultArtifacts와 동의·보존·삭제·마스킹 정책을 유지했다.

- 사용자 원본 요청은 `request`, `actor=user`, 기존 source로 기록한다.
- 실제 모델 tool 요청은 `tool_call`, `actor=model`, `retry_actor=model`과 기존 action/args/call/request ID로 기록한다. 이는 호출 주체 표식이며 매 호출이 재시도였다는 의미는 아니다.
- 실제 도구 결과는 `tool_result`, `actor=tool`; Host 검증은 별도 `host_verification`, `actor=host`다. 실패 원문·오류 코드·승인 결과는 상세 결과에 남는다.
- 모델 상태는 `task_status`, `actor=model`; 종료 기록에는 `model_report`, `host_validation`, `raw_model_text`를 분리했다.
- Worker의 원문 `model_response`와 Host의 표시용 `final_response`를 구분한다. 표시용 final에는 `actor=host`, `representation=display`를 남긴다.
- Gateway/GUI의 completed/partial/failed/blocked/cancelled/needs_user_input/unverified를 저장소까지 보존한다. 통신·provider 요청은 기존 model_input/request ID/capture_stage 기록으로 tool 선택과 구분하며 새 모델 행동으로 합성하지 않는다.
- 직접 사용자 조작의 기존 출처·승인·취소 및 후속 user request 기록은 유지한다. Host 검사와 progress 문자열을 모델 실행 성공 예제로 생성하지 않는다.

데이터셋 생성·QLoRA·병합·학습 실행은 하지 않았다. 새로운 학습 성공 판정기를 만들지 않았다. 비밀정보는 기존 sanitize/Artifact 정책을 거친다.

## 7. 런타임 및 설치 상태

- 저장소 Engine, Sidecar 지침/결과 축약, Speak schema/catalog, GUI Worker, Native Gateway에 연결했다. report 요청은 실제 Host tool-request 경로를 사용하는 fixture로 검증했다.
- Sidecar 지침은 외부 실행 보고를 안내하지만 일반 설명에는 도구나 JSON을 강제하지 않는다. discovery·권한 표면과 generic `tool_choice=auto`/사용자 명시 설정을 유지한다. 작업 키워드별 required 전환은 없다.
- Overlay/Sync 원본에서 제거된 함수/후속 실행 로직을 복원하는 참조가 없음을 검색했다. generic required+respond wire 기능은 사용자 설정을 위한 기술 프로토콜로 보존했고 self-check가 통과했다.
- 설치 Core 위치는 `C:/Users/kwakm/.iris-light/agent/iris-agent.slot-fe0b0ccff366459b`. Phase 02에서 수정한 vendor의 `turn_final_response.py`, `turn_tool_validation.py`는 여전히 설치 슬롯과 다르다. 이번 Phase에서 vendor Core나 슬롯을 다시 변경하지 않았다.
- 설치기의 `verify_owned_core_source(..., bundled=True)`로 manifest 19개 파일 검증이 통과했다. 이 검사는 텍스트 개행을 정규화한다. 초기 raw-byte 비교에서 3개 CRLF 파일이 달랐으나 설치기 계약에 맞춘 검증은 일치했다.
- 실행 중 프로세스의 import 객체, 설치 memory/Skill/config, 설치된 Core를 갱신하거나 재시작하지 않았다. 따라서 **저장소 반영 완료와 현재 설치본 운영 반영 완료를 구분한다.**

## 8. 필수 검증 결과

최종 실행 결과는 아래 기록으로 확정한다.

| 필수 항목 | 검사 |
|---|---|
| 1. 유효 증거 | 실제 Host tool_request → typed result → report → verified_completed fixture |
| 2. 무증거 외부 완료 차단 | missing_evidence, 자연어/JSON final만 있는 unreported, 큐에만 들어간 이메일 |
| 3. 존재하지 않는 증거 | call/request/execution ID 각각 위조, 빈/불완전 참조, 자기 보고 도구를 실행 증거로 사용 금지 |
| 4. 타세션 차단 | session/turn/action/source 일치 검사, 기존 Todo 원장·승인 scope 검사 |
| 5. 일부 성공 ≠ 전체 완료 | partial/remaining/미완료 하위 작업, 누락 read, Wiki batch 실패, 후속 호출로 보고 무효화 |
| 6. 구조화 오류 | 승인 거절, 잘못된 인자, exit code 없음/비정상, MCP source/isError, schema 필드 오류 |
| 7. 문구 기반 실행 없음 | 완료/질문/약속 6개 표현의 UI 보존, Host handler 미호출, Core final-stop fixture |
| 8. 일반 대화 | 도구·report 없음, 설명·코드 예시 원문 유지, no implicit read/write |
| 9. 취소·상한 | Engine/agent-loop 취소, 승인/중복 차단, generation·length/repeated-call 관련 기존 focused 검사 |
| 10. 기록 구분 | model tool_call/task_status vs host_verification, raw_model_text, GUI/Gateway 저장 상태, 마스킹/Artifact 기존 검사 |

최종 관련 23개 파일 통합 결과: **279 passed, 1 live deselected, 6 subtests passed — 70.64초**. 마지막 GUI 비연결 함수/필드 정리 후 model-driven·chat-scroll·wiki-selected **29 passed, 2 subtests passed**. 최종 증거 중복 사용 회귀 추가·수정 후 completion-evidence·host-evidence·Engine runtime·승인 계약 **56 passed**(신규 Phase 03 파일의 25개 테스트 포함). 이 후속 실행은 앞 통합 결과와 중복되므로 수치를 합산하지 않는다.

실행 명령은 `python -X utf8 -m pytest <관련 파일> -q -m 'not live' --tb=short`. 대상은 `tests/`의 `test_wave19_completion_evidence`, `test_wave19_model_driven`, `test_wave18_host_evidence`, `test_wave19_final_recovery`, `test_iris_engine_runtime`, `test_iris_engine_sidecar`, `test_iris_engine_agent_loop`, `test_iris_engine_approval`, `test_unified_approval_contract`, `test_gateway_execution_history`, `test_execution_capture_v2`, `test_execution_store_v2`, `test_wave18_tool_surface_compact`, `test_wave19_hotfix_phase02`, `test_wave19_document_intelligence`, `test_document_contracts`, `test_wiki_selected_model`, `test_wiki_batch_save`, `test_wiki_save_flow`, `test_wiki_original_forced`, `browser/test_browser_agent`, `test_chat_scroll`, `test_past_chats`의 `.py` 파일이다.

Self-check 10개: runtime의 `_check_turn_verify`, `_check_turn_todo_host_attest`, `_check_turn_todo_evidence`, `_check_todo_manage_host`, `_check_tool_force`; engine의 `_check_tool_surface`, `_check_tool_use_line`; UI의 `_check_file_write_claim`(5 tests), `_check_no_toolcalls_gate`, `_check_wiki_save_intent`가 통과했다. 변경 Python AST 및 `git diff --check`도 확인했다. 기존 live 표시 테스트 1개는 요청에 따라 제외했으며 새로운 skip은 없다.

## 9. 최종 잔여 작업 및 Phase 04 최소 시나리오

**이번 Phase의 완료 조건은 저장소 구현·Fixture 검증 기준이다. 아래는 미검증/후속 작업이며 Phase 04를 시작하지 않았다.**

1. 정상 설치·동기화·재시작 후 vendor Core/제품 Host/지침/실제 설정의 일치를 확인해야 한다. 실제 추론을 요구하는 설치 검증을 우회하지 않았다.
2. 모델이 실행 작업을 누락 없이 external task로 보고하는지 확인해야 한다. 외부 실행을 선언하지 않은 자연어 완료는 Host verified로 표시하지 않지만, Host가 자연어를 분석해 누락 작업을 찾아내지는 않는다.
3. 현재 이메일 UI 도구의 실제 결과는 queued다. 완료 영수증이 없는 전송을 verified로 표시하지 않는다. 실제 SMTP/provider 완료 결과를 동기적/조회 가능한 도구 결과로 연결하는 후속 작업이 필요하다.
4. arbitrary third-party MCP가 반환하는 사실의 진위까지 Host가 독립 재실행해 증명하지 않는다. 연결된 실행기의 structured 결과/출처/승인을 검증하는 경계이며 실제 서비스 검증은 남아 있다.
5. 이전 turn 증거의 report 재사용은 지원하지 않는다. 기존 Todo 완료 상태/기록은 보존되지만, 사용자 입력 후 이어지는 복합 작업의 모델 보고 방식은 실제 모델로 확인해야 한다.
6. 제품 외 opt-in upstream CLI/Gateway의 `/goal`, pre_verify/plugin/kanban 등 모든 외부 조합을 이 제품 계약으로 확대하거나 검증 완료로 주장하지 않는다. 이번 제품 경로의 일반 final은 자연어로 재개하지 않는다.

Phase 04 최소 필수 시나리오:

- 일반 대화·코드 예시·이메일 초안: 불필요한 도구/계획/report 없이 종료하며 실행 성공으로 오표시하지 않음.
- 단일 파일 생성: 실제 도구 → 내용 readback → 정확한 증거 참조 → 상태 보고. 자연어 완료만 내는 변형은 unreported 유지.
- 복합 요청(파일 생성 + 실행 검증 + Wiki 저장): 각 작업 구분, 하나 실패/차단 시 partial·remaining, 전체 완료 과대 보고 없음.
- 유효하지 않은 인자/도구 오류/누락 증거: 모델이 기존 loop에서 직접 재시도·다른 도구·질문·중단을 선택. Host 자동 실행 없음.
- 승인 거절/취소/상한/반복 호출: 권한 우회와 중복 부작용 없이 종료, 구조화 상태와 실제 기록 일치.
- 위조 call/execution/request ID 및 다른 세션/turn 증거: 거부 후 모델이 올바르게 수정하거나 미완료 보고.
- Native+MCP 복합 작업, MCP 실패 및 큰 Artifact 축약: 증거 참조 유지, 검색만 하고 읽었다고 보고하지 않음.
- 이메일: queued와 실제 provider 전송 완료 구분, 승인이 없는 전송은 없음.
- 첨부 PDF/다중 파일: 읽은 범위와 전체 요청 범위 구분, 누락 파일·페이지·검증 작업을 보고에 포함.
- 사용자 입력 후 이어지는 작업, report 후 추가 호출/실패: 최신 상태로 다시 보고하며 이전 완료 보고를 재사용하지 않음.
- 동일 대화의 다른 언어·완료/질문/약속 표현: Host 실행 결과와 후속 실행이 문구에 영향받지 않음.
- 기록 감사: 모델 도구 선택·Host 검증·사용자 직접 조작·통신 재시도·raw/display·승인·취소의 구분 및 비밀 마스킹.

별도 상태 DB, 추가 의도 모델, 반복 검증 LLM, 새로운 학습 pipeline은 도입하지 않았다.
