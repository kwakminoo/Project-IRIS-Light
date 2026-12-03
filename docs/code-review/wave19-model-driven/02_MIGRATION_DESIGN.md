# Wave 1.9 Phase 01 — Migration Design

기준: [감사 원장](01_RULE_BASED_AUDIT.md). 이 문서는 설계이며 Phase02 구현을 시작하지 않았다.

## 1. 설계 결정

**모델이 의미·계획·도구·계속/질문/최종응답을 결정한다. Host는 환경·권한·실행·객관적인 결과를 책임진다.**

새 중앙 Intent Router, 별도 의도 분류 모델, 필수 보조판단 회차, 중복 task-state 저장소를 만들지 않는다. 기존 UserTurnDispatcher, Tool Registry/Discovery, ActionRegistry, Native MCP binding, ExecutionContext, HostEvidenceLedger, TurnTodoHost, ResultArtifacts, ExecutionHistory를 재사용한다.

모델이 요청하지 않은 파일 읽기·쓰기·위키 저장·후속 턴을 Host가 대신 발생시키지 않는다. 사용자가 누른 명시적 UI 버튼, 등록된 보안 입력, 승인 응답, 긴급중단은 자연어 요청과 다른 typed event로 유지한다. 네트워크/프로토콜 복구는 동일 요청의 bounded retry이며 새로운 사용자 목적이나 실행 도구를 발명하지 않는다.

## 2. 개선 전후 흐름

### 현재

~~~mermaid
flowchart TD
 U[텍스트·음성 요청] --> V[Voice 의미매칭]
 V --> D[Dispatcher]
 V --> A[통화·알림 직접행동]
 D --> I[GUI NL 인터셉트]
 I --> W[위키·PDF·Skill·UI 직접행동]
 I --> C[키워드 컨텍스트 조회]
 C --> S[키워드 도구 사전선별]
 S --> M[LLM]
 M --> H[Host 권한·실행·증거]
 H --> R[Host 추가 read / hint]
 R --> M
 M --> G[Core 문장판정 재진행]
 G --> M
 M --> F[NL 필수증거 / GUI verify]
 F --> X[코드펜스 파일쓰기·후속턴]
 F --> O[표시·기록]
~~~

상자는 서로 다른 진입점의 결합 그림이다. benchmark는 GUI와 Host Runtime wrapper를 생략하고 Sidecar/Core 일부만 공유한다.

### 목표

~~~mermaid
flowchart TD
 U[User Request] --> C[Context Engine]
 C --> M[LLM]
 M --> Q[Tool Discovery / Selection]
 Q --> A[Host Authorization]
 A --> T[Tool Execution]
 T --> R[Structured Tool Result + Host Evidence]
 R --> M
 M --> K{모델 선택}
 K -->|Continue / tool call| Q
 K -->|Ask| B[기존 clarify UI]
 K -->|Final| F[Final Response + 실제 실행 상태 표시]
 E[명시적 UI·보안입력·승인·긴급중단] --> A
~~~

보안 이벤트는 필요한 승인/취소/입력 처리로만 들어간다. 그림의 Authorization은 기존 승인·경로·세션 검증이며 의미판단 서비스가 아니다.

## 3. 기존 구성요소별 책임

| 구성요소 | 맡을 책임 | 제거/금지할 책임 |
|---|---|---|
| UserTurnDispatcher | session별 queue, 동시성, 취소, 명시 입력 source | 요청 분야/목적 분류 |
| Context Engine | 사용자 원문, 선택 workspace, 명시 첨부 manifest/안전한 preview, 허용 session state, 기존 todo/run facts, token budget | 문장에 따라 today/wiki/code/past를 자동검색 |
| LLM | 의미·계획·검색어·도구 인자·필요한 추가정보·작업 진행/종료 | Host 증거 토큰 발급/권한 조작 |
| Tool Registry/Discovery | 허용 도구 목록, schema version, describe, 모델 query ranking, bounded results | 사용자 문장으로 분야를 정해 도구 숨김 |
| Host Authorization | exact binding, schema, args, scope/principal, path, approval fingerprint, 세션/턴/워크스페이스, cancellation | 자연어를 새로운 실행 승인으로 변환 |
| Tool handler | 모델이 선택한 action과 검증된 args 실행 | 결과를 보고 다음 도구 자동선택 |
| Host Evidence/Todo | 실제 file/hash/exit/status/result와 token, 기대 action 검증 | 요청문장으로 mandatory action 추측, 문장상 완료를 증거로 승격 |
| Artifact/History | 원시/표시/Host 변환 구별, provenance, 큰 결과 참조, scope, 보존/삭제/학습 동의 | 합성 동작을 모델 원본 행동으로 위장 |
| UI/IDE/Voice | 표시, 기존 버튼, approval/clarify, STT 전달, 긴급 stop | 일반 NL를 독립 명령 언어로 실행 |

## 4. 최소 인터페이스 계약

### 4.1 Context

기존 StatelessTurn/ExecutionContext/attachments를 확장·정리하며 새 TurnRouter나 별도 세션 DB를 만들지 않는다.

- 사용자 원문을 그대로 유지한다. “계속”이라는 키워드 때문에 임의의 과거 세 문장을 새 목적처럼 연결하지 않는다. 기존 대화/현재 todo 상태 자체가 모델의 맥락이다.
- Context에는 현재 workspace/session, capability, explicit attachment id/name/media-type/size 및 권한 있는 제한 preview를 넣는다.
- 문서 preview는 page_count, 읽은 범위, unread/error/coverage, source_id를 유지한다. 일부 페이지 읽기를 전체 이해로 표시하지 않는다.
- URL을 문장에 적었다는 이유만으로 fetch하지 않는다. 모델이 web.run_extract를 선택한다. 사용자가 파일을 첨부한 명시적 등록/preview는 기술 입력 처리로 남긴다.
- 일반 자료 search ranking과 chunk budget은 유지한다. 로그인→login/signin 같은 수작업 task 어휘 확장은 제거 후보다.
- 긴 코드/log 축약, 원문 artifact 참조, 사용자 원문의 보존, KV cache/Flash Attention/context 측정은 그대로 둔다.

### 4.2 Discovery와 도구 가용성

기존 tool_search → tool_describe → tool_call 및 직접 노출된 최소 도구를 재사용한다. canonical action과 model-facing alias는 기존 binding에서만 변환한다.

1. 도구 집합은 surface/principal/capability/설치 상태로 결정한다. 요청문의 web/wiki/code/mail 단어는 입력으로 사용하지 않는다.
2. 작은 고정 discovery schema 예산을 먼저 확보한다. 나머지는 지연 로딩한다. 예산이 부족하면 명확한 context-budget 오류를 반환하며 일부 도구만 남기는 의미적 fallback을 만들지 않는다.
3. tool_search의 query는 모델이 제공한다. 그 query로 catalog를 ranking하는 것은 명시적인 검색 구현이다.
4. tool_describe는 binding/schema fingerprint를 갖는 현재 정의를 반환한다. 실행 시에도 변경 여부를 다시 검증한다.
5. unknown tool은 실패와 후보 이름을 반환한다. 유사이름 하나를 Host가 골라 실행하지 않는다. 하위호환 alias는 사전에 문서화된 동일 action의 일대일 매핑만 허용한다.
6. generic tool_choice=required + respond 또는 auto 정책은 provider capability 설정이다. NL 목적에 따라 required 도구를 달리 강제하지 않는다.
7. UI 홈/IDE/Gateway/benchmark 모두 같은 semantic-neutral surface builder를 사용하되 권한과 실제 가용 도구 차이는 유지한다.

### 4.3 실행 요청 및 결과

새 독립 프로토콜을 만들지 않고 기존 ToolRequest/EngineToolBinding/MCPToolBinding/ok_result/ResultArtifacts를 재사용한다.

| 필드/정보 | 소유자 | 계약 |
|---|---|---|
| model tool name, arguments, tool_call_id | 모델+transport | 유효한 명시 호출이어야 함 |
| canonical action, schema fingerprint, turn/session/workspace, principal | Host | 모델 args의 trust field는 제거; Host 별도 채널에서 부착 |
| approval request/fingerprint | Host/UI | 변경된 args/schema에 과거 승인을 재사용하지 않음 |
| ok/status/error_code/data | 실제 handler | 진행중·부분·실패를 success로 덮지 않음 |
| path/content hash/exit code/provider result | 실제 실행기 | 파일/프로세스/원격 결과로 검증 |
| evidence token | HostEvidenceLedger | 세션·todo·action 일치, 재사용 방지 |
| artifact reference | ResultArtifacts | 원문 보존, 권한/scope 검사, bounded read |
| actor/origin 및 parent call | 기존 execution event의 metadata | 모델 호출, 명시 UI, transport recovery 구분; 새 병렬 로그 시스템 금지 |

Host가 추가 read를 합성하는 R30은 제거한다. 검색 결과의 후보 경로와 “이 결과에는 본문이 없음”을 structured result로 반환하면 모델이 필요한 read를 호출한다. continuation이 필요해도 새로운 user 메시지처럼 위조하지 않는다.

### 4.4 완료·실패·질문

- 일반 Final Response는 모델이 낸다. Host가 문장을 분류하여 성공/실패/계속으로 재판정하지 않는다.
- 실제 도구 실행 성공과 전체 사용자 목적의 달성은 다르다. UI는 확인된 파일/실행 facts와 모델의 완료 설명을 구별한다.
- 이미 존재하는 todo.manage/TurnTodoHost의 typed item, expected_action, Host evidence를 사용한다. 모든 평범한 답변에 todo 생성이나 extra planning tool을 강요하지 않는다.
- 완료 todo는 Host가 발급한 일치하는 토큰이 있어야 한다. 모델이 계획에서 작업을 누락했다는 의미적 문제는 Host의 새 regex로 보정하지 않는다. 사용자 검토/계약 회귀/benchmark가 품질을 평가한다.
- 누락된 typed evidence가 있으면 unresolved todo 상태 및 실제 오류를 모델에 반환한다. 도구를 Host가 대신 실행하지 않는다.
- schema/permission/cancellation/protocol 오류는 typed error다. 모델의 “완료했습니다” 같은 문자열을 검사하지 않는다.
- clarify는 기존 UI와 pending request id를 사용한다. 답변 문장의 물음표/선택표현을 Host가 찾아 새 workflow를 구성하지 않는다.
- file implementation이라는 분류만으로 모든 성공을 partial로 바꾸는 정책은 없앤다. 실제 부작용과 검증 범위의 제한은 그대로 보인다.
- GUI와 NativeGateway는 같은 completion_status를 전달·저장한다. foreground 후처리 전 final을 success로 기록하지 않는다.

### 4.5 Voice·UI·보안 입력

통화 수락/거절/끊기, 알림 읽기/반복/중지의 기존 액션을 같은 control registry에 typed tool로 노출한다. VoiceIntent enum/state guard는 버튼과 도구 구현의 재사용 가능 영역이다. NL matcher·fuzzy 발음선택은 일반 요청 경로에서 제거한다.

긴급 stop, 명시 wake-word 설정, echo suppression, dedupe, barge-in/cancel, STT가 켜진 상태 검사는 유지한다. 음성 도메인용 별도 intent classifier/model은 추가하지 않는다. 기존 버튼은 즉시 동작하며 모델 장애 시에도 긴급중단은 동작해야 한다.

설치 secret/path 입력과 승인 응답은 이미 발급된 요청ID에 바인딩한다. 새 “설치” 키워드가 security pending state를 대체하거나 다른 세션의 입력을 소비하지 못하게 한다.

## 5. 도구 커버리지와 누락

이름은 주로 canonical control action이다. content_extract 같은 model alias는 기존 speak_capability/engine binding으로 해석하며 별도 alias router를 추가하지 않는다.

| 기능/제거 대상 | 현재 인터페이스 | 커버리지 및 변경 |
|---|---|---|
| 웹 자동검색/URL 읽기 R01–04 | web.run_search, web.run_extract (control_actions/web.py) | 충분; 모델 명시 query/url |
| 위키 조회/생성/이동/삭제 R06–12 | wiki.search/list_notes/read_note/write_user_note/import_content/import_pages/move_notes/delete_note/reprocess_note | 충분; source/mode/path를 명시, inbox 존중; 별도 folder classifier 호출 제거 |
| 문서/PDF 읽기 | content.extract, vision.analyze_attachment, artifact.read | page range/coverage 유지; preview 밖 추가읽기는 모델 |
| PDF 저장 R13/14 | note.export_pdf (action_catalog.json:675; control_actions/wiki.py) | 충분. 새 pdf.save 도구를 만들지 않음 |
| code fence 쓰기 R22 | project.write_file, project.apply_patch, ide.edit/save | 충분; 코드펜스는 설명으로만 렌더. 사용자가 누른 저장 버튼은 유지 |
| 프로젝트 실행 | project.run, shell.run, 실행 상태/로그/취소 도구 | 충분; build_run_command/venv/exit 검증 보존 |
| 프로젝트 검색/열기 R47 | project.find_similar, ide.open_folder, project.list_parents | 후보 목록 반환 후 모델이 정확한 path 선택. project.open_similar 자동선택은 deprecated 또는 후보반환으로 수정 |
| 이미지 코드 작성 R50 | project.write_image_code, vision.analyze_attachment/content.extract | 공유 추출 구현 보존; 자동 pipeline만 제거 |
| IDE/workspace/mic | ide.enter_companion/exit_companion, workspace.open_*, voice.mic_* | 기존 버튼/스키마 재사용. 준비중 workspace는 실제 능력으로 광고하지 않음 |
| 이메일/일정 | email.* / calendar.* handlers | 이미 명시 도구. UI 전환 NL intercept만 제거; 전송/변경 승인 유지 |
| extension 설치 R14/45 | extension.install_github | 충분; secure pending input·scope·command safety·approval 보존 |
| Skill 선택/실행 R16/17 | skill.list/view/manage, learning.list/get/run/run_status | 충분; id/params를 모델 선택. 학습 녹화/start/stop 프로토콜 보존 |
| 과거 대화/개인 memory | chat.search_past, memory.search/save/update/delete | 충분; 자동 키워드 read/nudge 제거. 명시 config preload는 별개 |
| 필수행동/완료 R29–31 | todo.manage + TurnTodoHost + HostEvidenceLedger | 기존 typed 기대 action/증거 사용; 자유문장 completion_requirement 삭제 |
| 통화/알림 R18 | 내부 _run_voice_intent/기존 버튼; notify.add_alert는 생성만 가능 | **불충분**. Phase02 첫 단계에서 기존 registry에 call.control / alert.control 등 typed action 제안. 이름은 설계안이며 현재 존재한다고 표시하지 않음 |
| pinned monitor R15 | 내부 monitor snapshot/analyze_soon; get_state에는 해당 상세 없음 | **불충분**. get_state에 snapshot 확장, refresh가 필요하면 명시 monitor.refresh. 기존 monitor 객체 재사용 |
| diagram 지침 R34/M02–03 | diagram.render | 충분; IR/schema 및 실제 diagnostics 유지. 과업 키워드 제한 제거 |
| TTS R64 | voice.synthesize/play 및 현재 tone flags | 기능 유지. Phase03에서 optional tone metadata 검토; 신규 분류 모델 금지 |
| Core inline-shell R44 | 제품 native skill.view는 plain text; shell.run 있음 | Core 대안입구 지원 시 shell을 별도 명시 tool로. off 기본값 유지 |
| upstream /goal R68 | Core 별도 GoalManager+aux judge; IRIS NativeGateway와 다른 입구 | 새 IRIS에 이식하지 않음. 지원 필요 시 기존 todo/주모델 상태로 통합하는 Phase03 범위 |

## 6. Phase02 — 순서와 독립 검증 단계

각 단계는 **먼저 실패하는 contract/regression → 최소 변경 → focused check → 관련 Iris core checks → runtime 영향 시 실제 local-model turn** 순서다. 이전 단계 회귀를 고치고 통과하기 전 다음으로 넘어가지 않는다. 아래 검증은 계획이며 Phase01에서 실행하지 않았다.

### 02-A. 실행 경계와 도구 부족분부터 닫기

- discovery 최소 예산/모든 허용도구 도달성, call/alert/monitor typed tool을 기존 registry에 통합한다.
- 기존 approval/state guard를 연결하고 UI 버튼·긴급 stop을 보존한다.
- 실패 계약: 임의 사용자 문장에도 동일 권한/환경의 discovery는 동일; budget 아래에서도 hidden 도구를 search/describe/call할 수 있음.
- 실패 계약: 기존 voice/monitor 기능을 명시 tool로 실행/거부할 수 있음; approval unavailable은 실패.
- 이 단계 통과 전 해당 인터셉트를 제거하지 않는다.

### 02-B. 수신·컨텍스트의 의미판단 제거

- R01–04, R06/07, R14–18의 NL intercept/prelookup를 제거한다.
- 첨부 등록/preview, secure pending reply, typed UI events, state guards는 남긴다.
- 부정/인용/다국어/복합문/모델없음/ON-offline/OFF/home/IDE/voice 매트릭스에서 모델 Tool Call 전 read/write/network/workflow 실행 0이라는 실패 계약을 만든다.
- 검색/위키/PDF/Skill 작업은 fake tool calls로 커버하며 실제 local-model turn으로 누락 도구가 없는지 확인한다.

### 02-C. Host 암묵실행과 선별 제거

- R22 자동 fence write와 R30 synthetic read를 제거한다.
- R32의 keyword eager selection을 의미 중립 discovery로 바꾼다.
- R41의 fuzzy tool-name 실행을 unknown-tool result로 바꾼다.
- 실패 계약: 코드펜스만 나온 답변은 파일 변화 0; 검색/MCP 성공 뒤 model read call이 없으면 read 0; 비슷한 delete/write 이름은 실행 0.
- exact alias/schema/approval/replay/cancel/scope와 ResultArtifacts는 통과해야 한다.

### 02-D. 완료/복구의 책임 분리

- R21/23–27/29/31 및 Core R39/40의 NL 판단을 제거한다.
- existing todo 기대증거/actual result 검증을 유지하고 protocol 오류·실제 LSP/반복오류 한도만 남긴다.
- NativeGateway completion_status 손실과 GUI 기록 순서를 함께 고친다.
- 실패 계약: 동일 tool trace라면 final 문구·언어를 바꿔도 Host action/facts는 동일; “완료”만으로 토큰 발급/성공변경 불가; synthetic user continuation 0.
- valid final/질문/짧은 응답, missing schema, malformed tool_calls, cancellation late result를 각각 검증한다.

### 02-E. 정책 원본과 저장흐름 일치

- nudge/callback/M01–04의 고정 표현-도구 연결을 일반 tool 계약으로 정리한다.
- wiki path/classifier를 명시 모델 선택으로 전환하고 별도 보조분류 추론을 없앤다.
- 수정 원본/Core/overlay/설치동기화/변환 Skill/catalog가 같은 정책을 유지하게 한다.
- 실행 event에 모델/UI/Host recovery 출처를 기존 metadata로 기록한다. 녹화·학습 동의·보존/삭제 정책은 변경하지 않는다.
- 실패 계약: 설치/동기화 후 금지 규칙 재등장 0; raw와 display final이 연결되며 completed/partial/unverified가 GUI/Gateway에서 동일.

## 7. Phase03 — 정리와 평가

- caller/상태 생산자가 없는 wiki_command/passthrough/name_plan/live-vibe/image auto-pipe와 구 테스트를 제거한다. 공유 안전 파서·explicit tool code는 유지한다.
- 명시적으로 제품이 지원하는 별도 Core CLI/Gateway/Skill entry만 동일 계약으로 정렬한다. 사용하지 않는 upstream 전체 기능을 새 제품 구조로 확장하지 않는다.
- 설치 제3자 Skill의 keyword shortcut/자동 shell 정책은 소유권·업데이트 원본을 확인한 뒤 처리한다. 사용자의 선택된 workflow와 정상 사용법을 무조건 지우지 않는다.
- tone presentation은 기존 기능 손실 없는 범위에서 optional metadata로 정리한다.
- benchmark raw/iris track의 tools·max calls·tokens·provider options·model/profile·source hashes·runtime interventions를 기록한다. 공식 데이터변환/채점은 유지한다.
- 최소 회귀/실제 local turns가 통과한 뒤에만 승인된 평가 범위로 진행한다. Phase01의 “벤치마크 실행 금지”를 우회하는 자체 모델 probe를 만들지 않는다.
- 이전 hotfix의 실패 사례(PDF unverified/zero tools 등)는 fixture/회귀 요구사항으로 보존하되 과거 통과 숫자를 새 결과처럼 재사용하지 않는다.

## 8. 반드시 보존할 계약과 최소 검증

| 계약 | 보존 근거/인터페이스 | 최소 필수 확인 |
|---|---|---|
| Host Evidence | todo_evidence_ledger.py:34-94, runtime 실제 result | 위조/타세션/다른action/소비완료 token 거부 |
| schema/args | speak_capability.validate_tool_arguments, NativeMCPManager._validate_arguments | schema drift, remote $ref 차단, 잘못된 args 실행 0 |
| approval/UI | ActionRegistry.invoke, request_approval ledger, NativeGateway approval | 거절/취소/UI없음/인자변경 후 오래된 승인 실행 0 |
| 권한/path | resolve_under_root, resolve_delete_target, MCP binding/scope | traversal/symlink/잘못된 workspace/외부 scope 거부 |
| 환경동기화 | runtime_profile, manifest/overlay, interpreter binding | 설치·재시작 후 원본 일치, venv/current workspace 유지 |
| 세션·취소 | dispatcher/ExecutionContext/run slots/cancel | 병렬 session 교차사용 0, late result 영향 0 |
| 실제파일/실행 | write content match, verify_pdf_file, exitcode/run log | claim만으로 success 불가; 실제 path/hash/exit 확인 |
| context budget | chat_context/attachment coverage/Sidecar token budgets | long context·partial PDF·large tool result 원문 접근 유지 |
| KV/FA | 현재 runtime profile 및 llama/Ollama options | q8 cache·Flash Attention·context settings 의도치 않은 변화 0 |
| 지연schema | tool_search/describe/call + snapshot | 예산이 작은 경우도 discovery 경로 유지; context overflow 명시 실패 |
| 상세기록 | ExecutionHistory/ExecutionStore/ResultArtifacts | origin/actual result/partial 전달, 비밀 제거, 삭제/보존 기능 |
| 학습 | learning permission/recorder/ALOHA/local learner | 동의·start/stop·trace/run id 유지; 감사/대화가 자동학습을 시작하지 않음 |
| UI/IDE | 기존 control_actions 및 button handlers | 편집/저장/진단/task/log/preview/승인/stop 동작 유지 |

향후 focused 후보: tests/test_iris_engine_runtime.py, test_iris_engine_sidecar.py, test_iris_engine_approval.py, test_wave18_tool_surface_compact.py, test_wave18_mcp_gateway_extension.py, test_wave19_document_intelligence.py, test_wave19_hotfix_phase01.py/02.py/03.py, test_voice_turn_logic.py, test_user_turn_dispatcher.py, test_execution_capture_v2.py, test_gateway_execution_history.py 및 감사 원장의 직접 참조 테스트. 이는 일괄 전체 테스트 지시가 아니며 단계별 영향 범위로 선택한다.

## 9. 기능 손실·운영 위험 및 단계 종료

가장 큰 손실 위험은 (1) 인터셉트 제거 전에 call/alert/monitor 도구가 없는 경우, (2) discovery가 budget에서 밀리는 경우, (3) 안전/결과검증까지 regex 정리 대상으로 지우는 경우, (4) model final을 무조건 success로 기록하는 경우, (5) overlay/sync가 옛 정책을 복원하는 경우다.

별도 compatibility intent router로 임시 우회하지 않는다. 구 행태가 필요한 사용자 버튼은 typed UI action으로 보존하며, 모델/연결이 없으면 실제 능력 부재를 표시한다. 단계별 변경은 독립 커밋/되돌릴 수 있는 범위로 진행하되 사용자 미커밋 변경을 덮지 않는다.

Phase02 각 제거 단계는 대체 도구의 명시 호출·승인·결과검증·표시·기록이 모두 연결돼야 종료한다. 마지막에는 “남은 구현/미확인/삭제하지 않은 조건부 entry”를 별도 보고한다. 본 문서는 그 검증을 통과했다는 주장이 아니다.
