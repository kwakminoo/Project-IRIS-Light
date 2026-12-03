# Phase 02 — Context Architecture

2026-12-03 KST. Phase 01의 실제 할당 기준 Runtime Profile과 `context_budget.py`를 유지하고 기존 문맥 경계를 확장했다. 새 Context Manager 서비스, 외부 Vector DB, 추가 의존성은 만들지 않았다.

## 기존 문제와 책임 경계

`chat_messages`가 UI 원문 정본이고 `chat_context_state`는 모델에게 보낼 활성 뷰다. 기존 `_summary()`는 은퇴한 메시지의 content와 model_content를 거의 그대로 이어 붙였다. 메시지 외곽 비용 외에는 실질적인 절감이 어려워 큰 대화에서는 안전하게 압축을 거부했다. 이 원문 보존 동작을 삭제나 최근 N개 자르기로 대체하지 않았다.

일반 대화에는 다른 채팅방이 자동으로 들어오지 않는다. `past_chats.py`의 검색은 명시적인 `chat.search_past`/`session_search` 호출에서만 실행한다. Memory, Wiki, 모델 전환 archive/handoff와 현재 대화 원문은 서로 다른 저장소와 접근 경계를 유지한다.

| 요소 | 생성·전달 경로 | 최종 책임 |
|---|---|---|
| System / Identity | GUI의 작업 지침 + Core SOUL/project prompt | 기존 필수 지침·권한·승인 규칙 유지 |
| Execution Protocol | Sidecar `_TOOL_RESULT_POLICY` | 시스템 부분과 분리한 추정, 같은 토큰 중복 합산 방지 |
| Tool Schemas | `tool_surface.py`의 요청별 선택 + search/describe/call | 전체 도구 스키마 주입 없음; 기존 이름 유지 |
| Current User Request | ChatSession → active_messages → inference_messages | 현재 요청 원문 유지 |
| Recent / Old Conversation | SQLite `chat_messages` / `chat_context_state` | 토큰 목표에 맞춰 완료된 옛 턴만 은퇴; 최신 교환 보존 |
| Task State | 기존 TurnTodoStore + ExecutionHistory | session에 속한 Todo와 최신 실행 상태; 모델 주장과 host 증거 구분 |
| Attachments | AttachmentStore → 일반 추출기 → model_content | 첫 발췌 / 이후 참조 / 명시적 범위 조회 |
| Tool Results / Artifacts | Engine → ResultArtifacts → Core tool messages | 원본의 기존 privacy-safe 저장, 요약 외곽·ID, 권한 확인 후 범위 조회 |
| Memory / Wiki | 기존 관련 검색 및 tool result | 전체 Wiki/다른 대화 자동 주입 없음 |
| Model Switch Handoff | 기존 `context_handoff.py`, `context_archive.py` | 세대별 archive/토큰/보존 정책 유지; 이번 단계에서 별도 요약기 추가 없음 |

## 최종 세 계층

1. **Recent Conversation**: 최근 교환과 현재 요청은 원문으로 남는다. 은퇴 범위는 메시지 개수가 아니라 실제 입력 예산과 압축 후 추정 비용으로 선택한다. 실행 중 Core의 tool_call/tool_result 연결과 최신 결과는 제거하지 않는다.
2. **Structured Task State**: 은퇴 기록은 메시지 ID를 가진 시간순 사용자 요구·수정 인용, assistant의 미검증 결정·진행 메모, 원문 참조로 표현한다. 사용자 요구사항은 전부 보존한다. 기존 Todo의 상태·의존성·turn ID·host evidence를 재사용하고, 현재 session의 최신 ExecutionHistory 상태를 별도로 전달한다. `partial`, `unverified`, `blocked`, `failed`를 성공으로 승격하지 않는다.
3. **Archived Conversation**: 원문은 기존 SQLite에 그대로 남는다. 기존 `session_search`에 `scope=current`, message_id, start_line, line_count, column을 선택적으로 추가했다. host-bound session으로만 조회하며 모델이 넘긴 conversation_id나 현재 화면의 다른 채팅 ID는 권한 근거가 아니다. 기존 기본값 `scope=past`와 다른 대화 검색 동작은 유지한다.

긴 assistant 코드/로그 블록은 원문 메시지 ID, 줄 위치, 크기, SHA256 참조로 바꾼다. prose와 사용자 조건을 추측해서 의미 요약하지 않는다. 정확한 코드가 필요한 후속 작업은 해당 원문 범위를 조회해야 한다. 현재 채팅 조회는 응답당 8,000자, 최대 100줄/3건이며 연속 조회 위치를 반환한다.

## Artifact 및 첨부

기존 Artifact Store의 7일 보존, 256MiB quota, privacy filtering, session/workspace/principal와 원본 action grant 검사를 유지했다. 저장된 결과의 SHA 검증과 만료·삭제·오류 확인을 통과한 최신 실행의 참조만 다음 턴에 제한된 메타데이터로 제공한다. 전체 실행 로그를 주입하지 않으며 ExecutionHistory 기록을 꺼도 Artifact의 기존 저장·조회는 동작한다.

참조에는 action, 실행/호출 ID, 원본 실행 상태, exit code, storage_status, 크기, SHA, `text_fields`가 포함된다. `text_fields`는 `/data/content`, `/data/stdout` 같은 실제 저장 필드와 문자·줄 수다. JSON 전체 줄 번호를 파일 본문 줄 번호와 혼동하지 않도록 추가했다. 범위 밖은 `range_status=out_of_range`이며 원본 action을 재실행하지 않는다. privacy 때문에 redacted/omitted/truncated된 내용이 완전히 복원된다고 주장하지 않는다.

PDF의 페이지별 추출/전달/부분/실패/추가 조회 상태와 기존 `content_extract`를 재사용한다. 큰 비PDF 첨부도 첫 처리 뒤 참조로 전환한다. 2,000자 이하의 짧은 비PDF 발췌는 참조 외곽이 더 커지는 것을 피하려고 유지한다. 파일 크기·수정 시각 변경 시 참조 캐시를 무효화하고, 삭제·권한·workspace 검사 실패는 오류로 반환한다. 과거 첨부 본문은 wire에서 줄이지만 SQLite 원문은 바꾸지 않는다.

발견한 결함: 기존 Sidecar는 **어떤 local.read_file이든 한 번 성공하면** 첨부 본문 전체를 제거했다. 이제 바깥 공백을 제외하고 실제 반환 본문과 동일한 중복만 제거한다. 무관한 파일 또는 부분 읽기는 첨부를 읽었다는 증거가 아니다.

## 압축 정책과 Core

- 60% 미만: 별도 요약 추론 없음. 기존 선택 도구·관련 발췌 유지.
- 60% 이상: 기존 Provider 경계에서 긴 과거 결과를 참조 외곽으로 줄인다. 저장 참조가 없는 결과를 버리지 않는다.
- 80% 이상: `chat_context.compact()`가 완료된 옛 턴을 구조화된 원문 인용/참조로 바꾸고 70% 이하를 목표로 한다. 후보가 실제로 줄어들고 목표에 들어와야 원자적으로 상태를 갱신한다.
- 95% 이상: 최종 요청 계측에 NEAR_LIMIT 표시. 기존 reserve/margin/schema를 차감한 hard input gate를 최종 권위로 유지한다. 95% 자체를 별도의 파괴적 삭제 기준으로 쓰지 않는다.
- 안전한 절감 불가: 원문은 보존하고 NO_SAFE_REDUCTION 또는 CONTEXT_BUDGET_BLOCKED로 기록한다. 최종 Ollama gate가 초과 요청을 차단한다.

GPT-OSS 제품 경로는 기존처럼 Core LLM compression이 꺼져 있다. IRIS의 현재 대화 은퇴와 Sidecar의 동일 턴 결과 참조 전환은 서로 다른 대상이며 이중 LLM 요약을 하지 않는다. 다른 Provider의 기존 동작을 GPT-OSS 설정으로 일괄 변경하지 않았다.

## 변경 위치

- `iris/runtime/chat_context.py`: 기존 상태 확장, 구조화된 인용/참조, 명시적 재조회, 압축 통계, Todo/실행 상태 투영.
- `iris/ui/control_actions/chat.py`, `iris/infrastructure/speak_capability.py`: 기존 검색 도구의 현재 채팅 범위 확장.
- `iris/runtime/attachment_context.py`, `attachment_store.py`: 큰 비PDF 후속 참조, 작은 발췌 유지.
- `iris/storage/result_artifacts.py`, `iris/engine/runtime.py`: 접근 검증된 후속 참조와 저장 텍스트 필드 안내.
- `iris/engine/_sidecar_main.py`, `iris/context_budget.py`: 안전한 중복 제거, 실제 wire 구성별 비용 및 near-limit 계측.
- `iris/ui/window/main_window.py`, `iris/ui/widgets/context_ring.py`: 실제 wire 기준 압축 비용, 작업 상태와 압축 결과 Tooltip.

새 테이블이나 대화 원문 재작성은 없다. 기존 `chat_context_state`에 `optimization` JSON 컬럼만 추가한다. 기존 사용자 dirty 파일과 Phase 01 변경을 보존했다.

## 알려진 한계

임의의 긴 자연어를 안전하게 의미 요약하는 범용 추출기는 만들지 않았다. 요구사항과 산문만으로 예산을 채우면 명시적으로 차단될 수 있다. Artifact 자동 참조는 최신 결과 실행의 4,000자 메타데이터 인덱스이며 전체 과거 Artifact 검색 시스템이 아니다. 오래된 ID가 알려져 있으면 기존 artifact_read의 권한/보존 정책 안에서 조회할 수 있다. 모델 전환 Handoff의 기존 의미 요약 및 다른 Provider의 압축 정책 전면 재설계는 하지 않았다.
