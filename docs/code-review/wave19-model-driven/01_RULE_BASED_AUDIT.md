# Wave 1.9 Phase 01 — Rule-based Logic Audit

기준일: 2026-12-03 (Asia/Seoul). 기준 HEAD: 047b9c9b3e8f7df5c1e315adb8b91524f5c95810 (wave1.9.3). **정적 감사만 수행했다.** 제품 변경·추론·전체 테스트·공식 벤치마크·학습은 수행하지 않았다. “활성”은 진입점·설정에서 도달 가능한 코드라는 뜻이며, 해당 문장을 실행하여 부작용을 재현했다는 뜻이 아니다.

## 1. 결론

주모델 앞에서 조회할 자료와 도구를 고르고, 주모델의 Tool Call 없이 위키 문서를 저장하거나 코드 펜스를 파일로 쓰고, 검색/MCP 결과 뒤 Host가 파일을 대신 읽는 경로가 남아 있다. 추가 핵심은 **도구 스키마의 자연어 기반 사전 선별, Core의 문장 기반 재진행, 유사 도구명 자동 치환, 위키 폴더의 보조 분류 추론**이다.

모든 정규식이 제거 대상은 아니다. 스키마·승인·권한·경로·세션·취소·실제 파일/실행 증거·예산·프로토콜 파싱은 유지한다. “Agent ON이면 인터셉트 없음”, “benchmark이면 자동복구 없음”, “MEMORY 파일이 있으면 현재 Sidecar에 주입됨”은 모두 실제 코드와 다르다.

## 2. 조사·집계 방법

우선 23개 모듈을 모두 조사하고 호출자·Native/MCP handler·Core conversation loop·overlay·GUI/voice/gateway/benchmark 진입점을 따라 확장했다. 사용자 지정 검색어와 문자열 포함 분기를 검색했다. 범위는 iris, services, integrations, scripts, vendored Core/Runtime의 추적 소스와 실행 중 설치 슬롯이며 Markdown prompt/skill 및 TypeScript IDE도 포함한다. 제품 모듈 import 없이 AST·해시·CIM 프로세스·선택된 설정·SQLite read-only로 확인했다.

집계 단위는 다음과 같다.

- **R 항목**: 같은 판단/실행 책임의 묶음. 파일 전체 삭제 단위가 아니며 혼합 항목의 유지 부분은 별도 명시한다.
- **함수**: 원장에 선정한 (파일, qualified name, 정의행)의 중복 제거 수. 하나의 함수가 둘 이상의 R 항목에 나와도 한 번 센다.
- **C 조건**: 원장에 열거한 predicate family. 동의어 사전의 각 단어를 독립 규칙으로 부풀리지 않는다.
- **AST 판단식**: 선정 함수의 if/elif/conditional expression/while/assert/comprehension-if 각각 1개. 중첩함수는 별도로 선정됐을 때만 센다. 유지할 기술/안전 조건도 포함하며 AND/OR leaf 수는 별도 집계한다.
- **직접 호출 지점**: 정확한 import, 동일 모듈, self/cls로 연결한 (파일, 행, column, target). 테스트·self-check·과거 감사 측정 코드는 제품 호출과 분리. 객체 별칭·Qt signal·callback·동적 주입은 제외하므로 전체 런타임 호출 지점의 상한이나 실행 횟수가 아니다.
- **실행 경로**: E00–E24의 25개 경로. 중간 구간을 공유할 수 있다.
- **M 지침 항목**: prompt/skill 문서는 코드 함수 수와 별도로 기록한다.

| 집계 | 수 |
|---|---:|
| 범위 내 검색한 추적 소스/문서 | 3665 |
| 검색어 적중 파일 (규칙 수 아님) | 1570 |
| 정적 AST 파싱한 추적 Python | 3553 |
| 감사 R 항목 | 72 |
| R 관련 Python 파일 | 47 |
| 중복 제거 함수 | 185 |
| 설명 C 조건 | 214 |
| AST 판단식 | 967 |
| AND/OR leaf | 1442 |
| 제품 직접 정적 호출 지점 | 259 |
| 테스트/self-check 직접 호출 지점 | 372 |
| 실행 경로 | 25 |
| 별도 M 지침 항목 | 5 |

분류: Semantic Decision 30, Implicit Execution 10, Technical Parsing 8, Legacy / Unreachable 7, Deterministic Validation 17.

활성 분포: 활성 50, 조건부 15(일반13+Core 대안입구2), 레거시 5, 레거시/활성 혼합 2.


## 3. 작업 트리와 실제 런타임

| 대상 | 관측 결과 | 해석 |
|---|---|---|
| HEAD/이력 | 047b9c9b wave1.9.3; 이전 f9e81071 1.9, 3855c74c wave1.9_pdf, c75b75cd wave1.8_bench | 이전 구현 위에서 조사 |
| 실행 GUI | Python313 pythonw -m iris, 관측 PID44528 | 작업 트리 GUI |
| 실행 Sidecar | active slot venv Python으로 저장소 iris/engine/_sidecar_main.py 실행, PID41452/24956 | Core와 제품 Sidecar는 소스 위치가 다름 |
| active Core | C:/Users/kwakm/.iris-light/agent/iris-agent.slot-fe0b0ccff366459b | selection JSON과 실행 명령 일치 |
| Core manifest | 0.1.2+iris.a382af23; upstream a382af23f4c067d23463b5781958684c2cda82bc; Python >=3.14,<3.15 | wave 버전과 Core 버전 구분 |
| Core 비교 | vendor/iris-agent-core 추적 파일 2,901개 모두 byte 동일, 차이/누락 0 | venv/pycache 제외 추가 Python 파일 미발견; 프로세스 메모리 동일성은 미검증 |
| tool_choice overlay | 원본/Core/설치본 SHA256 329047a07c98b30591ef1aeb1b70660d5e7eae3a22880465458796ac6a91599b | 세 사본 일치 |
| absorbed overlay | vendor/iris-agent-runtime/overlays/absorbed_toolsets/absorbed_toolsets_snippet.py가 Core toolsets.py:245 이하에 그대로 포함 | Core terminal/browser/file/web 등은 제품 도구 소유로 제한 |
| IDE | ~/.iris-light/runtimes/iris-ide의 bridge/Theia node 실행 | 추적 파일 48/48, 양쪽 lib JavaScript 33/33 동일. node_modules 전체 동일성을 주장하지 않음 |
| Voice | .venv-voice의 services.voice_runtime.app 실행, PID10892/37680 | 저장된 voice_command_rules_enabled=true, tone routing=true |
| 기존 모델 서버 | llama-server PID44792, port55524, context131072, cache k/v q8_0, flash-attn on | 감사에서 시작/호출하지 않음; 설정 기본 모델과 동일시하지 않음 |
| agent 설정 | .env IRIS_AGENT_ENABLED=1, agent.tool_choice=required; intent_ack/stall/verify override 없음 | Core 기본 stall_guards=True, intent_ack=auto→Codex만, verify_on_stop=False |
| SOUL | integrations/hermes-soul/SOUL.md와 설치 SOUL 동일 | persona/정직성/안전 지침 보존 |
| Memory/Skill | nudge v45 존재; Sidecar skip_memory=True; 설치 SKILL.md 93개; 추적 control Skill 12개 설치본과 동일 | 파일존재·검색가능·주입·실행 구별; iris-agent 변환본과 추가 Skill은 설치 확장 |

설치 overlay 적용은 iris/infrastructure/agent_runtime.py:632, tool_choice 동기화는 iris/system/iris_agent_tool_choice.py:199, owned Core에서 재패치를 생략하는 경로는 iris/system/iris_agent_control_sync.py:1036,1091에서 확인했다. 설치 원본과 적용본을 모두 이관하지 않으면 재설치가 옛 정책을 복원할 수 있다.

### 기존 미커밋 변경

시작 시 수정 파일 11개는 다음과 같다.

- iris/engine/_sidecar_main.py, iris/engine/types.py, iris/infrastructure/runtime_profile.py
- iris/ui/chat/chat_panel.py, transcript_h1.py, transcript_writing.py, iris/ui/window/main_window.py
- tests/iris_engine_fake_agent.py, test_chat_scroll.py, test_past_chats.py, test_runtime_profile_integration.py

RESOURCE_BUSY 처리, 다른 로컬 모델의 메모리 점유 검사에서 임베더 제외, 채팅 렌더/스크롤, 과거 대화 출처 안내 표시 변경이 포함된다. _apply_past_chats의 표시 변경을 자동검색 재활성화로 오인하지 않았다.

조사 도중 별도 작업에서 iris/benchmark/runner.py와 swe_adapter.py의 evaluator stdout/stderr 보존 변경, docs/code-review/wave19-revalidation/ 및 tests/test_wave19_revalidation.py가 추가됐다. 이 작업도 보존했다. 최초 11개 파일 해시 대조 결과는 상태 보고서에 기록한다.

## 4. 실행 경로 원장

| 경로 | 실제 흐름 | 결론 |
|---|---|---|
| E00 | text/STT → UserTurnDispatcher.submit → session queue → _execute_user_turn_body | 큐/격리 유지; Dispatcher 자체는 의미분류기 아님 |
| E01 | _commit_recorded_user_turn_bound → _with_past_chats → classify/lookup → PastChatsWorker → 웹/위키/코드 | 의미선택/암묵조회 이관; wanted=False/search_past=False. browse만으로 today검색하지 않음 |
| E02 | 첨부등록/자료조건 → MaterialReadWorker, attachment_context → bounded context | 명시 첨부 preview 유지; NL에 따른 URL/폴더 확장 이관 |
| E03 | dispatch → document wiki gate(True) → parse/followup → local/async import → filing/classifier | Agent ON/OFF 모두 우회 가능; 보조모델 사용도 주모델의 tool선택을 대체하지 못함 |
| E04 | not wiki_requests_go_to_hermes() → wiki_command | gate가 항상 False인 레거시 |
| E05 | agent OFF → PDF/IDE/workspace/extension NL handler | OFF 조건부; 이미 열린 설치의 secret/dir 입력은 ON에서도 처리 |
| E06 | pinned status predicate → analyze_soon + 상태응답 | 활성모니터 필요; snapshot 도구 보완 |
| E07 | NOT(enabled AND online) → match_skill → 승인 → learned workflow | offline이 의미실행 경로를 켬; 승인 보존 |
| E08 | STT → voice matcher → call/alert 또는 input guards → Dispatcher | call/alert 의미매칭 이관; emergency/echo/wake/버튼 보존 |
| E09 | foreground done → no_toolcalls → verify → fence write → verify → UI/history | 실제 자동쓰기 가능. Runtime에서 먼저 실패하면 이 경로 미도달 가능 |
| E10 | foreground/away completion → decide_followthrough → timer → synthetic user turn | 약속/완료/질문 문장으로 자동재개 |
| E11 | Engine.run_turn → NL completion requirement → handler/evidence → synthetic read → final status | 필수행동 유추와 실행검증 분리 |
| E12 | Sidecar binding → user-keyword eager selection → budget → discovery → exact dispatch | 의미선별 제거; 모델 query의 검색 ranking 유지 |
| E13 | callback → diagram/shell hint → last tool message 변경; error budget | 의미힌트 이관, 객관적인 반복오류 중단 유지 |
| E14 | SOUL/system/skill/memory → prompt | persona/도구계약/보안 유지; memory 현재 skip |
| E15 | Core finish_text_response → ack/continue/degenerate → synthetic user → stop gates | NL 계속판단 이관; protocol/LSP/evidence 유지 |
| E16 | Core tool validation → _repair_tool_call → fuzzy name → executor | unknown tool을 모델에 반환; exact binding 이전 이름 변경 문제 |
| E17 | 별도 Core skill_view/CLI skill → preprocess → inline shell | 기본 off; IRIS native skill.view와 구별 |
| E18 | 명시 project tool → 유사폴더 선택 또는 파일/run 안전처리 | 특수명 boost/자동선택과 안전검사 구별 |
| E19 | live vibe/image pipe/naming helpers | pending 생산자 없음/noop gate/caller 없음; explicit image-code 공유기능은 살아있음 |
| E20 | 모델 Tool Call/NativeGateway → binding → schema/approval/context/cancel → Native/MCP | 유지할 실행 경계; upstream Core Gateway와 다른 입구 |
| E21 | 모델 텍스트 → TTS tone classifier | 표현 선택만; 일반 작업 실행과 분리, P2 |
| E22 | model/host events → execution history/artifact; 별도 learning recorder | 실행사실과 Host추가행동의 출처 보존 |
| E23 | benchmark iris track → agent_worker → Sidecar 직접 → native driver → official adapter | GUI/E11 Host wrapper 없음. E12/E13/E15/E16 공유 |
| E24 | upstream Core CLI/Gateway의 명시 /goal, voice route, config preload/plugin | 현재 제품 입구와 구별; goal 보조 judge를 새 IRIS 구조에 가져오지 않음 |

### GUI/연결 조건

| 기능 | ON+online | ON+offline | OFF | 추가 조건 |
|---|---|---|---|---|
| 문서 위키 NL 저장 | 가능 | 가능 | 가능 | documents_only source |
| pinned monitor 상태 | 가능 | 가능 | 가능 | 실제 활성 모니터 |
| learned skill NL 실행 | 꺼짐 | 가능 | 가능 | workflow 존재+사용자 승인 |
| 새 PDF/IDE/workspace/extension NL 처리 | 꺼짐 | 꺼짐 | 가능 | offline과 disabled는 다름 |
| pending 설치 secret/dir | 가능 | 가능 | 가능 | 요청이 이미 열림; 보안입력 이벤트 |
| 구 wiki_command | 꺼짐 | 꺼짐 | 꺼짐 | hard-True Hermes gate |
| final fence write | foreground done이면 가능 | final 도달 조건 | 가능 | root/plan/evidence 조건; 모든 code block을 쓰는 것은 아님 |
| voice call/alert | 설정·상태별 가능 | 동일 | 동일 | 현재 rules=true |

## 5. Prompt/Soul/Skill 별도 검토

| ID | 파일·행 | 판단/활성/대안 |
|---|---|---|
| M01 | iris/system/iris_agent_memory_nudge.py:15-108,145; R37 | v45의 특정 표현→IDE/mail/calendar/wiki/PDF/extension/image/diagram 연결. Sidecar skip_memory=True이므로 자동적용으로 계산하지 않음. 다른 입구와 sync 원본까지 정리; 보안·실체증거 지침 유지 |
| M02 | iris/ui/window/main_window.py:9492,9553-9560; R38 | filename 강제질문, 구조설명→diagram, 단일파일/bugfix/run→금지. 일반 능력설명으로 축소; persona 유지 |
| M03 | iris/ui/control_actions/action_catalog.json:261-262,675-676,976 및 control_actions 등록원본 | diagram one-per-turn/과업제한, PDF 구현방법 강제, wiki import 고정전략. 사용계약/효율 권장과 사용자 의미를 고정하는 부분 구별. 생성 catalog만 수정하지 않음 |
| M04 | integrations/hermes-skills/iris-control/iris-wiki/SKILL.md:51-56, iris-work-start/SKILL.md:5 및 설치 skills/iris-agent/* | Use-when 예시는 정상 도구설명으로 유지 가능. “Local Iris may handle save…” 우회전제와 고정 프로젝트/부모폴더 선택 갱신. 추적 control 12개 동일; native 변환본 별도 |
| M05 | C:/Users/kwakm/.iris-light/agent/skills/creative/baoyu-infographic/SKILL.md:173 | Keyword Shortcuts가 사용자 표현으로 layout을 강제. 선택된 Skill 내부 지침이며 Host router/자동실행으로 세지 않음. 사용자 선택 preset/참고표 전환 후보; 제3자 소유권 확인 후 Phase03 |

설치 Skill 93개의 정적 텍스트에서 inline-shell/keyword shortcut/always-use/must-call류도 확인했다. 대부분 문법·정확한 CLI 사용·선택된 workflow 설명이다. 외부 script/remote service 내부까지 감사했다는 뜻은 아니다.

SOUL은 persona, 한국어 기본, 정직성, 안전 지침으로 유지한다. Sidecar _agent_context_flags:1322는 memory를 항상 skip하며 benchmark에서는 context/SOUL도 끈다. Ollama compact prompt override(:610-618)는 identity+system+허용 project context를 사용하므로 stock prompt 파일이 있다는 이유만으로 전부 주입된다고 단정하지 않는다.

## 6. 벤치마크와 실행/학습 기록

providers.py:202의 raw 경로와 :248의 iris 경로를 분리했다. iris는 agent_worker.py:58에서 Sidecar를 직접 호출하여 GUI dispatcher 및 Engine._read_turn_events를 통과하지 않는다.

| 개입 | GUI 일반 turn | 공식 adapter iris track |
|---|---|---|
| GUI wiki/PDF/voice intercept, fence write | 조건별 가능 | 없음 |
| Host NL requirement + synthetic read | 가능 | 없음 |
| keyword eager selection | 있음 | 있음 |
| diagram/shell callback nudge | 있음 | 설치됨; matching tool/result가 있어야 발동 |
| file implementation 조건부 policy | 있음 | benchmark=True이면 생략 |
| Core ack/continue/fuzzy repair | provider/설정별 가능 | 동일 조건부 경로 |
| SOUL/memory/project | 입구/provider별 | flags로 억제; memory는 양쪽 skip |
| 평가 schema 변환/공식 채점/native transport | 해당 없음 | 유지 |

official.py:19-58의 데이터 변환, :61-77의 IFEval strict/loose 채점, BFCL/τ²/SWE adapter 및 NativeStepDriver는 평가 로직으로 유지한다. capture-only AST 모드의 execution-not-performed 결과를 실제 실행 성공으로 계산하지 않는다. classify_failure는 실행 오류 분류이지 사용자 의도 분류가 아니다. scripts의 과거 제품 smoke/bench entry는 공식 adapter 점수와 같은 경로로 간주하지 않는다.

현재 iris track은 **IRIS 시스템이 결합된 평가**다. 본 감사는 과거 점수의 무효/향상/악화를 실측하지 않았다. 다음 Phase에서는 raw model output, name repair, discovery, injected continuation, 실제 call/result, scorer outcome을 분리 기록한다.

실행 기록은 engine/runtime.py:836-839,1071-1083,1279-1283, storage/execution_history.py:174-219, execution_store.py/result-store를 확인했다. learning/manager.py, recorder.py, aloha_learner.py, local_learner.py는 사용자가 시작한 기록/학습 흐름이다. 실행기록을 모두 자동학습에 넣는다는 근거는 찾지 못했다. Core trajectory는 agent_init.py:2113 기본 False, benchmark는 Sidecar:1415에서 명시 False다. 별도 활성화 시 합성 user와 수정된 tool 결과를 원시 모델행동으로 오인하지 않도록 출처를 보존해야 한다.

## 7. 우선순위와 추가 결함

**P0**: R07/R14/R17/R18/R22의 모델 미선택 실행, R29/R30의 필수도구 유추·Host 대리 read, R32의 의미기반 tool surface, R41의 fuzzy 실행 대상 치환. 대체 도구를 먼저 노출하고 제거한다.

**P1**: 비명시 컨텍스트 조회, 위키 분류/원문판정, 성공/계속 판단, hint/prompt 강제, 기록 상태 일관성.

추가 발견:

1. Sidecar:640-644에서 discovery bridge가 예산에 못 들어가면 deferred bindings도 snapshot에서 빠진다. 의미선별 삭제 전에 최소 discovery 예산을 보장해야 한다.
2. main_window.py:6358-6389의 final 기록/DB landing이 foreground UI verify보다 앞선다. :6766-6769는 바뀐 답을 추가 assistant row로 기록할 수 있다. :5714-5716에 worker partial/unverified 전달 보완은 이미 있지만, 후단 UI 수정/자동쓰기와 최초 final 기록의 불일치 가능성은 남는다.
3. native_gateway.py:414-415,437-439는 TurnFinished.completion_status를 보존하지 않고 finished→success로 기록한다. GUI와 Gateway의 완료 의미가 달라지는 정적 결함이다.
4. wiki_filing.py:38-47에서 classify 경로의 명시 inbox가 무시될 수 있다. 사용자/주모델의 path를 보존해야 한다.
5. voice matcher 호출(:7427)이 echo/dedupe/긴급 stop(:7429-7441)보다 앞선다. 재현하지 않았으나 입력순서 회귀조건으로 포함한다.
6. Memory/변환 Skill/catalog의 생성·동기화 원본도 이관하지 않으면 옛 정책이 다시 생긴다.

**P2**: 죽은 wiki parser/passthrough/live-vibe/naming/image pipeline, 표현용 tone classifier, 지원하기로 한 upstream 대안입구/제3자 Skill. 공유 안전 파서와 명시 image-code 기능은 삭제하지 않는다.

## 8. 항목별 감사 원장

정의행·조건·호출·활성·모델우회·실제 부작용·오분류·유지/대체근거·테스트를 기록한다. 테스트는 정적 참조일 뿐 이번 Phase 실행 결과가 아니다. “직접참조 없음”은 동적 호출/상위 통합 테스트의 부재 증명이 아니다.

### R01 — Semantic Decision / P1

- 위치·함수:
  - [iris/knowledge/answer_grounding.py:36](../../../iris/knowledge/answer_grounding.py#L36) — classify_turn (L36–46)
  - [iris/knowledge/answer_grounding.py:49](../../../iris/knowledge/answer_grounding.py#L49) — turn_has_grounding_material (L49–55)
  - [iris/knowledge/answer_grounding.py:58](../../../iris/knowledge/answer_grounding.py#L58) — wants_wiki_lookup (L58–62)
  - [iris/knowledge/answer_grounding.py:65](../../../iris/knowledge/answer_grounding.py#L65) — wants_iris_structure (L65–74)
- 활성: **활성**; 경로 **E01**.
- 호출 경로·게이트: main_window._with_past_chats:5538 → 분류/lookup → PastChatsWorker:5654
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 모델 전 조회 선택; 파일 변경 없음
- 오분류/손실 가능성: 부정·인용·복합요청·비한국어, browse와 today 동작 불일치
- 제거/유지 근거와 대체 인터페이스: web.run_search / wiki.search / chat.search_past / local.search_files를 모델 호출

판단 조건:

- R01-C01: 뉴스/arxiv → browse
- R01-C02: 날씨·시세·오늘 → today (코드/계산 제외)
- R01-C03: 자료·이력 → stored
- R01-C04: 위키 저장 → action
- R01-C05: 위키 읽기와 저장 분리
- R01-C06: Iris 구조 표현과 어떻게 조합

관련 테스트(정적 참조, 미실행): [iris/browser/_check_intent.py:148](../../../iris/browser/_check_intent.py#L148), [iris/browser/_check_intent.py:149](../../../iris/browser/_check_intent.py#L149), [iris/knowledge/answer_grounding.py:146](../../../iris/knowledge/answer_grounding.py#L146), [iris/knowledge/answer_grounding.py:147](../../../iris/knowledge/answer_grounding.py#L147), [iris/knowledge/answer_grounding.py:148](../../../iris/knowledge/answer_grounding.py#L148), [iris/knowledge/answer_grounding.py:149](../../../iris/knowledge/answer_grounding.py#L149), [iris/knowledge/answer_grounding.py:150](../../../iris/knowledge/answer_grounding.py#L150), [iris/knowledge/answer_grounding.py:151](../../../iris/knowledge/answer_grounding.py#L151), [iris/knowledge/answer_grounding.py:152](../../../iris/knowledge/answer_grounding.py#L152), [iris/knowledge/answer_grounding.py:153](../../../iris/knowledge/answer_grounding.py#L153) (나머지는 호출 명세)

주변 회귀 후보: [tests/test_past_chats.py](../../../tests/test_past_chats.py)

### R02 — Implicit Execution / P1

- 위치·함수:
  - [iris/knowledge/answer_grounding.py:98](../../../iris/knowledge/answer_grounding.py#L98) — today_search (L98–107)
- 활성: **활성**; 경로 **E01**.
- 호출 경로·게이트: PastChatsWorker.run:117 → today_search → run_search
- 모델 우회: 예 — 주모델의 해당 Tool Call 없이 실행한다. 보조모델 사용/승인 존재 여부는 실행 조건과 구별한다.
- 실제 부작용/영향: 모델 전 외부 검색
- 오분류/손실 가능성: 예시·번역 요청도 검색; 검색 실패가 답변 차단
- 제거/유지 근거와 대체 인터페이스: 기존 web.run_search, 실패 결과를 모델에 반환

판단 조건:

- R02-C01: 뉴스/속보 포함 → google_news
- R02-C02: 기타 today → google

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [tests/test_past_chats.py](../../../tests/test_past_chats.py)

### R03 — Implicit Execution / P1

- 위치·함수:
  - [iris/ui/window/main_window.py:5511](../../../iris/ui/window/main_window.py#L5511) — MainWindow._with_past_chats (L5511–5672)
- 활성: **활성**; 경로 **E01**.
- 호출 경로·게이트: _commit_recorded_user_turn_bound:5509 → _with_past_chats:5511 → PastChatsWorker / _keyword_bound
- 모델 우회: 예 — 주모델의 해당 Tool Call 없이 실행한다. 보조모델 사용/승인 존재 여부는 실행 조건과 구별한다.
- 실제 부작용/영향: 모델 전 위키/코드/웹 조회 및 프롬프트 주입
- 오분류/손실 가능성: 함수명과 실제 동작 불일치; 추가 지연·오류가 턴에 개입
- 제거/유지 근거와 대체 인터페이스: 사용자 첨부·세션상태만 Context Engine; 나머지 명시적 검색

판단 조건:

- R03-C01: today/wiki/iris 중 하나 → 사전 검색
- R03-C02: 자료 존재 → stored 보정
- R03-C03: 타임아웃 → 위키 키워드 fallback
- R03-C04: wanted=False → 이전대화 자동검색 비활성

관련 테스트(정적 참조, 미실행): [tests/test_past_chats.py:458](../../../tests/test_past_chats.py#L458)

주변 회귀 후보: [tests/test_past_chats.py](../../../tests/test_past_chats.py)

### R04 — Implicit Execution / P1

- 위치·함수:
  - [iris/knowledge/material_excerpt.py:140](../../../iris/knowledge/material_excerpt.py#L140) — turn_should_read_materials (L140–156)
  - [iris/knowledge/material_excerpt.py:177](../../../iris/knowledge/material_excerpt.py#L177) — _section_folder (L177–202)
  - [iris/knowledge/material_excerpt.py:205](../../../iris/knowledge/material_excerpt.py#L205) — _one_section (L205–227)
  - [iris/knowledge/material_excerpt.py:230](../../../iris/knowledge/material_excerpt.py#L230) — build_material_block (L230–251)
- 활성: **활성**; 경로 **E02**.
- 호출 경로·게이트: main_window._continue_user_turn_bound:5351 → MaterialReadWorker → build_material_block
- 모델 우회: 예 — 주모델의 해당 Tool Call 없이 실행한다. 보조모델 사용/승인 존재 여부는 실행 조건과 구별한다.
- 실제 부작용/영향: 모델 전 파일/폴더/URL 읽기
- 오분류/손실 가능성: 요약 대상 아닌 URL 자동접속; 첫3개를 전체자료로 오인
- 제거/유지 근거와 대체 인터페이스: 첨부 manifest/허가된 bounded preview 유지; content_extract/web.run_extract/local.read_file

판단 조건:

- R04-C01: 위키저장/PDF저장 의도 → 제외
- R04-C02: 첨부/@path/URL → 자동 읽기
- R04-C03: 폴더 → 목록40·첫3파일
- R04-C04: URL → fetch

관련 테스트(정적 참조, 미실행): [iris/ui/_check_material_excerpt.py:101](../../../iris/ui/_check_material_excerpt.py#L101), [iris/ui/_check_material_excerpt.py:105](../../../iris/ui/_check_material_excerpt.py#L105), [iris/ui/_check_material_excerpt.py:109](../../../iris/ui/_check_material_excerpt.py#L109), [iris/ui/_check_material_excerpt.py:118](../../../iris/ui/_check_material_excerpt.py#L118), [iris/ui/_check_material_excerpt.py:61](../../../iris/ui/_check_material_excerpt.py#L61), [iris/ui/_check_material_excerpt.py:72](../../../iris/ui/_check_material_excerpt.py#L72), [iris/ui/_check_material_excerpt.py:76](../../../iris/ui/_check_material_excerpt.py#L76), [iris/ui/_check_material_excerpt.py:80](../../../iris/ui/_check_material_excerpt.py#L80), [iris/ui/_check_material_excerpt.py:90](../../../iris/ui/_check_material_excerpt.py#L90), [iris/ui/_check_material_excerpt.py:97](../../../iris/ui/_check_material_excerpt.py#L97)

주변 회귀 후보: [iris/ui/_check_material_excerpt.py](../../../iris/ui/_check_material_excerpt.py)

### R05 — Technical Parsing / KEEP

- 위치·함수:
  - [iris/knowledge/material_excerpt.py:37](../../../iris/knowledge/material_excerpt.py#L37) — _classify (L37–63)
  - [iris/knowledge/material_excerpt.py:66](../../../iris/knowledge/material_excerpt.py#L66) — _resolve_raw (L66–83)
  - [iris/knowledge/material_excerpt.py:86](../../../iris/knowledge/material_excerpt.py#L86) — collect_sources (L86–137)
- 활성: **활성**; 경로 **E02**.
- 호출 경로·게이트: R04 → collect_sources
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 명시적 참조 파싱, 경로 확인
- 오분류/손실 가능성: 파싱 성공을 실행 권한으로 해석하면 위험
- 제거/유지 근거와 대체 인터페이스: 재사용; 첨부등록 및 명시적 도구인자에 한정

판단 조건:

- R05-C01: 경로 존재/파일형/URL 구분
- R05-C02: source 최대6·URL최대3

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [iris/ui/_check_material_excerpt.py](../../../iris/ui/_check_material_excerpt.py)

### R06 — Semantic Decision / P1

- 위치·함수:
  - [iris/knowledge/wiki_save_intent.py:59](../../../iris/knowledge/wiki_save_intent.py#L59) — is_wiki_save_intent (L59–68)
  - [iris/knowledge/wiki_save_intent.py:71](../../../iris/knowledge/wiki_save_intent.py#L71) — wants_summarize (L71–73)
  - [iris/knowledge/wiki_save_intent.py:125](../../../iris/knowledge/wiki_save_intent.py#L125) — parse_wiki_save_request (L125–166)
  - [iris/knowledge/wiki_save_intent.py:173](../../../iris/knowledge/wiki_save_intent.py#L173) — keep_wiki_batch (L173–178)
  - [iris/knowledge/wiki_save_intent.py:181](../../../iris/knowledge/wiki_save_intent.py#L181) — followup_wiki_save (L181–200)
- 활성: **활성**; 경로 **E03**.
- 호출 경로·게이트: main_window:5148,4881 → parse/followup → wiki import
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 실행 대상·내용·모드 결정, R07에서 저장
- 오분류/손실 가능성: 저장하지마/저장 방법/관련 인용 오검출; 다른 첨부에 이전 작업 전이
- 제거/유지 근거와 대체 인터페이스: wiki.import_pages / wiki.write_user_note 명시적 source/mode/path

판단 조건:

- R06-C01: 위키+저장 또는 첨부+(저장/위키)
- R06-C02: 요약/정리 → summarize
- R06-C03: 본문 참조표현 → 직전 assistant
- R06-C04: 키워드 → batch 유지
- R06-C05: pending+빈문장+새첨부 → 이전저장 재개

관련 테스트(정적 참조, 미실행): [iris/ui/_check_wiki_save_intent.py:16](../../../iris/ui/_check_wiki_save_intent.py#L16), [iris/ui/_check_wiki_save_intent.py:17](../../../iris/ui/_check_wiki_save_intent.py#L17), [iris/ui/_check_wiki_save_intent.py:18](../../../iris/ui/_check_wiki_save_intent.py#L18), [iris/ui/_check_wiki_save_intent.py:23](../../../iris/ui/_check_wiki_save_intent.py#L23), [iris/ui/_check_wiki_save_intent.py:31](../../../iris/ui/_check_wiki_save_intent.py#L31), [tests/test_document_contracts.py:156](../../../tests/test_document_contracts.py#L156), [tests/test_document_contracts.py:157](../../../tests/test_document_contracts.py#L157), [tests/test_document_contracts.py:158](../../../tests/test_document_contracts.py#L158), [tests/test_wiki_batch_save.py:28](../../../tests/test_wiki_batch_save.py#L28), [tests/test_wiki_batch_save.py:79](../../../tests/test_wiki_batch_save.py#L79) (나머지는 호출 명세)

주변 회귀 후보: [iris/ui/_check_wiki_save_intent.py](../../../iris/ui/_check_wiki_save_intent.py), [tests/test_wiki_save_flow.py](../../../tests/test_wiki_save_flow.py)

### R07 — Implicit Execution / P0

- 위치·함수:
  - [iris/ui/window/main_window.py:4526](../../../iris/ui/window/main_window.py#L4526) — MainWindow._start_wiki_import_async (L4526–4586)
  - [iris/ui/window/main_window.py:4881](../../../iris/ui/window/main_window.py#L4881) — MainWindow._try_local_wiki_save (L4881–4986)
- 활성: **활성**; 경로 **E03**.
- 호출 경로·게이트: _execute_user_turn_body:5161 → _try_local_wiki_save:4881 → import_pages/import_to_wiki 또는 worker
- 모델 우회: 예 — 주모델의 해당 Tool Call 없이 실행한다. 보조모델 사용/승인 존재 여부는 실행 조건과 구별한다.
- 실제 부작용/영향: Agent ON/OFF 무관 모델의 도구선택 없이 문서 저장; 보조모델 호출 가능
- 오분류/손실 가능성: 설명 요청 오인, 비동기 실패/분류가 완료표시와 불일치
- 제거/유지 근거와 대체 인터페이스: 기존 wiki.import_pages handler 재사용; 모델호출 선행

판단 조건:

- R07-C01: local_document_wiki_save_enabled=True
- R07-C02: documents_only와 source 존재
- R07-C03: 선택모델 있음 → import worker
- R07-C04: 모델 없음 → raw 직접저장

관련 테스트(정적 참조, 미실행): [tests/test_wiki_original_forced.py:152](../../../tests/test_wiki_original_forced.py#L152)

주변 회귀 후보: [tests/test_wiki_save_flow.py](../../../tests/test_wiki_save_flow.py), [tests/test_wiki_save_notice.py](../../../tests/test_wiki_save_notice.py)

### R08 — Legacy / Unreachable / P2

- 위치·함수:
  - [iris/ui/wiki_turn.py:12](../../../iris/ui/wiki_turn.py#L12) — wiki_requests_go_to_hermes (L12–14)
  - [iris/ui/wiki_turn.py:17](../../../iris/ui/wiki_turn.py#L17) — local_document_wiki_save_enabled (L17–19)
  - [iris/ui/wiki_turn.py:22](../../../iris/ui/wiki_turn.py#L22) — try_wiki_command (L22–33)
  - [iris/ui/wiki_turn.py:181](../../../iris/ui/wiki_turn.py#L181) — _start (L181–233)
- 활성: **레거시+활성게이트**; 경로 **E04**.
- 호출 경로·게이트: main_window:5158 → not True로 차단; 5161의 별개 save gate는 통과
- 모델 우회: 현재 일반 제품 경로에서는 없음. 혼합된 활성 gate/공유 helper는 조건을 따로 확인한다.
- 실제 부작용/영향: 구 위키 명령 실행은 불가, 문서저장은 실제 활성
- 오분류/손실 가능성: 게이트 이름만 보고 모든 위키 우회가 제거됐다고 오판
- 제거/유지 근거와 대체 인터페이스: command 경로 참조 정리; 문서 gate는 R07과 제거

판단 조건:

- R08-C01: wiki_requests_go_to_hermes 항상 True → parse command 불가
- R08-C02: local_document_wiki_save_enabled 항상 True → R07 활성

관련 테스트(정적 참조, 미실행): [iris/ui/wiki_turn.py:241](../../../iris/ui/wiki_turn.py#L241), [iris/ui/wiki_turn.py:242](../../../iris/ui/wiki_turn.py#L242), [tests/test_wiki_original_forced.py:46](../../../tests/test_wiki_original_forced.py#L46)

주변 회귀 후보: [iris/ui/wiki_turn.py](../../../iris/ui/wiki_turn.py)

### R09 — Legacy / Unreachable / P2

- 위치·함수:
  - [iris/knowledge/wiki_command.py:52](../../../iris/knowledge/wiki_command.py#L52) — _wants_summary (L52–53)
  - [iris/knowledge/wiki_command.py:56](../../../iris/knowledge/wiki_command.py#L56) — _wants_translate (L56–57)
  - [iris/knowledge/wiki_command.py:60](../../../iris/knowledge/wiki_command.py#L60) — _wants_replace_only (L60–64)
  - [iris/knowledge/wiki_command.py:67](../../../iris/knowledge/wiki_command.py#L67) — _wants_keep (L67–70)
  - [iris/knowledge/wiki_command.py:73](../../../iris/knowledge/wiki_command.py#L73) — _wants_delete (L73–76)
  - [iris/knowledge/wiki_command.py:85](../../../iris/knowledge/wiki_command.py#L85) — _wants_list (L85–88)
  - [iris/knowledge/wiki_command.py:91](../../../iris/knowledge/wiki_command.py#L91) — _wants_open_note (L91–98)
  - [iris/knowledge/wiki_command.py:101](../../../iris/knowledge/wiki_command.py#L101) — _wants_create (L101–104)
  - [iris/knowledge/wiki_command.py:170](../../../iris/knowledge/wiki_command.py#L170) — parse_wiki_command (L170–237)
- 활성: **레거시**; 경로 **E04**.
- 호출 경로·게이트: R08 → parser → local wiki actions (현재 gate 차단)
- 모델 우회: 현재 일반 제품 경로에서는 없음. 혼합된 활성 gate/공유 helper는 조건을 따로 확인한다.
- 실제 부작용/영향: 현재 일반 GUI에서 없음; 재활성 시 직접 변이
- 오분류/손실 가능성: 조합 요청에서 첫 일치가 나머지 소거
- 제거/유지 근거와 대체 인터페이스: wiki 기존 도구로 대체 후 parser 제거; UI 버튼 보존

판단 조건:

- R09-C01: 요약/번역/교체/보존/삭제/목록/열기/생성 표현 순서

관련 테스트(정적 참조, 미실행): [iris/knowledge/wiki_command.py:242](../../../iris/knowledge/wiki_command.py#L242), [iris/knowledge/wiki_command.py:246](../../../iris/knowledge/wiki_command.py#L246), [iris/knowledge/wiki_command.py:250](../../../iris/knowledge/wiki_command.py#L250), [iris/knowledge/wiki_command.py:254](../../../iris/knowledge/wiki_command.py#L254), [iris/knowledge/wiki_command.py:262](../../../iris/knowledge/wiki_command.py#L262), [iris/knowledge/wiki_command.py:265](../../../iris/knowledge/wiki_command.py#L265), [iris/knowledge/wiki_command.py:267](../../../iris/knowledge/wiki_command.py#L267), [iris/knowledge/wiki_command.py:268](../../../iris/knowledge/wiki_command.py#L268), [iris/knowledge/wiki_command.py:270](../../../iris/knowledge/wiki_command.py#L270), [iris/knowledge/wiki_command.py:271](../../../iris/knowledge/wiki_command.py#L271) (나머지는 호출 명세)

주변 회귀 후보: [iris/knowledge/wiki_command.py](../../../iris/knowledge/wiki_command.py)

### R10 — Semantic Decision / P1

- 위치·함수:
  - [iris/knowledge/wiki_save_intent.py:203](../../../iris/knowledge/wiki_save_intent.py#L203) — reject_attachment_rewrite (L203–217)
- 활성: **활성**; 경로 **E03**.
- 호출 경로·게이트: ui/control_actions/wiki.py:271 → reject_attachment_rewrite
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 모델의 명시적 write 차단
- 오분류/손실 가능성: 첨부와 무관한 별도 메모까지 차단
- 제거/유지 근거와 대체 인터페이스: source_id/provenance로 원문 import와 새노트 구분; 검증은 유지

판단 조건:

- R10-C01: 첨부 문서 확장자 하나라도 존재 → write_user_note 거부

관련 테스트(정적 참조, 미실행): [tests/test_wiki_batch_save.py:94](../../../tests/test_wiki_batch_save.py#L94), [tests/test_wiki_batch_save.py:98](../../../tests/test_wiki_batch_save.py#L98), [tests/test_wiki_batch_save.py:99](../../../tests/test_wiki_batch_save.py#L99)

주변 회귀 후보: [tests/test_wiki_save_flow.py](../../../tests/test_wiki_save_flow.py)

### R11 — Semantic Decision / P1

- 위치·함수:
  - [iris/knowledge/wiki_filing.py:38](../../../iris/knowledge/wiki_filing.py#L38) — _explicit_rel (L38–47)
  - [iris/knowledge/wiki_filing.py:50](../../../iris/knowledge/wiki_filing.py#L50) — file_user_note (L50–103)
  - [iris/knowledge/wiki_filing.py:106](../../../iris/knowledge/wiki_filing.py#L106) — open_classifier (L106–131)
  - [iris/knowledge/wiki_filing.py:134](../../../iris/knowledge/wiki_filing.py#L134) — filing_kwargs (L134–146)
- 활성: **활성**; 경로 **E03**.
- 호출 경로·게이트: wiki control/write/import → filing_kwargs → file_user_note → classify_note
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 선택 폴더로 파일 쓰기; 보조분류모델 가능
- 오분류/손실 가능성: 사용자 지정 inbox 무시, 추가추론으로 주모델 판단 대체
- 제거/유지 근거와 대체 인터페이스: wiki.write_user_note의 명시적 rel/path 존중, 모델이 폴더 선택; 미지정이면 문서화된 inbox

판단 조건:

- R11-C01: classify=True이면 명시적 inbox 경로 무시
- R11-C02: 경로 없으면 classifier
- R11-C03: 모델/임베더 없으면 inbox

관련 테스트(정적 참조, 미실행): [iris/knowledge/_check_wiki_filing.py:112](../../../iris/knowledge/_check_wiki_filing.py#L112), [iris/knowledge/_check_wiki_filing.py:119](../../../iris/knowledge/_check_wiki_filing.py#L119), [iris/knowledge/_check_wiki_filing.py:130](../../../iris/knowledge/_check_wiki_filing.py#L130), [iris/knowledge/_check_wiki_filing.py:136](../../../iris/knowledge/_check_wiki_filing.py#L136), [iris/knowledge/_check_wiki_filing.py:150](../../../iris/knowledge/_check_wiki_filing.py#L150), [iris/knowledge/_check_wiki_filing.py:161](../../../iris/knowledge/_check_wiki_filing.py#L161), [iris/knowledge/_check_wiki_filing.py:171](../../../iris/knowledge/_check_wiki_filing.py#L171), [iris/knowledge/_check_wiki_filing.py:172](../../../iris/knowledge/_check_wiki_filing.py#L172), [iris/knowledge/_check_wiki_filing.py:78](../../../iris/knowledge/_check_wiki_filing.py#L78), [iris/knowledge/_check_wiki_filing.py:91](../../../iris/knowledge/_check_wiki_filing.py#L91) (나머지는 호출 명세)

주변 회귀 후보: [iris/knowledge/wiki_filing.py](../../../iris/knowledge/wiki_filing.py)

### R12 — Semantic Decision / P1

- 위치·함수:
  - [iris/knowledge/wiki_classify.py:73](../../../iris/knowledge/wiki_classify.py#L73) — _best (L73–81)
  - [iris/knowledge/wiki_classify.py:162](../../../iris/knowledge/wiki_classify.py#L162) — _from_model (L162–184)
  - [iris/knowledge/wiki_classify.py:187](../../../iris/knowledge/wiki_classify.py#L187) — classify_note (L187–241)
- 활성: **활성**; 경로 **E03**.
- 호출 경로·게이트: R11 → classify_note → _from_model/_ask
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 파일위치 의미결정, 추가추론
- 오분류/손실 가능성: 유사한 분야 오분류, 주모델 계획과 저장위치 불일치
- 제거/유지 근거와 대체 인터페이스: 폴더 catalog/list와 기존 write 인자로 통합; 검색 ranking 자체는 유지

판단 조건:

- R12-C01: 임베딩 최대점+folder boost로 폴더 선택
- R12-C02: 벡터 실패/부족 → namer 보조모델
- R12-C03: dynamic 폴더 → 분야 이름 별도 모델
- R12-C04: 점수 불충분 → inbox

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [iris/knowledge/wiki_classify.py](../../../iris/knowledge/wiki_classify.py)

### R13 — Semantic Decision / P1

- 위치·함수:
  - [iris/knowledge/pdf_export.py:45](../../../iris/knowledge/pdf_export.py#L45) — is_pdf_save_intent (L45–53)
  - [iris/knowledge/pdf_export.py:56](../../../iris/knowledge/pdf_export.py#L56) — output_path_for (L56–66)
- 활성: **조건부**; 경로 **E05**.
- 호출 경로·게이트: main_window._try_local_pdf_save:4988 (agent disabled)
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: R14에서 실제 파일 작성
- 오분류/손실 가능성: 부정/인용·기존 PDF 읽기·출력 위치 오인
- 제거/유지 근거와 대체 인터페이스: 기존 note.export_pdf의 text/source와 path 명시 인자

판단 조건:

- R13-C01: PDF 단어+생성/저장, 위키 단어 제외
- R13-C02: 문장 경로/이름 추출, 없으면 Documents/IRIS/iris-note.pdf

관련 테스트(정적 참조, 미실행): [iris/ui/_check_pdf_export.py:25](../../../iris/ui/_check_pdf_export.py#L25), [iris/ui/_check_pdf_export.py:26](../../../iris/ui/_check_pdf_export.py#L26), [iris/ui/_check_pdf_export.py:27](../../../iris/ui/_check_pdf_export.py#L27), [iris/ui/_check_pdf_export.py:28](../../../iris/ui/_check_pdf_export.py#L28)

주변 회귀 후보: [iris/ui/_check_pdf_export.py](../../../iris/ui/_check_pdf_export.py)

### R14 — Implicit Execution / P0

- 위치·함수:
  - [iris/ui/window/main_window.py:4631](../../../iris/ui/window/main_window.py#L4631) — MainWindow._try_local_extension_install (L4631–4711)
  - [iris/ui/window/main_window.py:4988](../../../iris/ui/window/main_window.py#L4988) — MainWindow._try_local_pdf_save (L4988–5035)
  - [iris/ui/window/main_window.py:9312](../../../iris/ui/window/main_window.py#L9312) — MainWindow._try_local_ide_control (L9312–9354)
  - [iris/ui/window/main_window.py:9356](../../../iris/ui/window/main_window.py#L9356) — MainWindow._try_local_workspace_control (L9356–9452)
- 활성: **조건부**; 경로 **E05**.
- 호출 경로·게이트: _execute_user_turn_body:5173-5229 → local handlers
- 모델 우회: 예 — 주모델의 해당 Tool Call 없이 실행한다. 보조모델 사용/승인 존재 여부는 실행 조건과 구별한다.
- 실제 부작용/영향: 파일저장, UI전환, extension설치 가능
- 오분류/손실 가능성: 다른 내용 PDF저장; 연결상태별 의미 상이
- 제거/유지 근거와 대체 인터페이스: note.export_pdf/ide/workspace/extension.install_github 도구; secret/dir는 pending 요청ID 이벤트로 보존

판단 조건:

- R14-C01: agent disabled → PDF/IDE/workspace/새 extension 자연어 처리
- R14-C02: pending extension secret/dir 응답은 enabled에도 처리
- R14-C03: PDF 내용은 직전 assistant 우선

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [iris/ui/_check_pdf_export.py](../../../iris/ui/_check_pdf_export.py), [iris/system/_check_github_extension_install.py](../../../iris/system/_check_github_extension_install.py)

### R15 — Implicit Execution / P1

- 위치·함수:
  - [iris/ui/window/main_window.py:277](../../../iris/ui/window/main_window.py#L277) — is_pinned_status_question (L277–289)
  - [iris/ui/window/main_window.py:4779](../../../iris/ui/window/main_window.py#L4779) — MainWindow._try_local_pinned_status (L4779–4798)
- 활성: **활성**; 경로 **E06**.
- 호출 경로·게이트: _execute_user_turn_body:5167 → _try_local_pinned_status:4779
- 모델 우회: 예 — 주모델의 해당 Tool Call 없이 실행한다. 보조모델 사용/승인 존재 여부는 실행 조건과 구별한다.
- 실제 부작용/영향: 모델없이 상태응답, analyze_soon 호출
- 오분류/손실 가능성: 인용·설정질문과 실제 상태조회 혼동
- 제거/유지 근거와 대체 인터페이스: get_state에 pinned monitor snapshot 확장; 필요 시 monitor.refresh 도구 제안

판단 조건:

- R15-C01: 고정/모니터 표현+상태질문, 제어표현 제외
- R15-C02: active pinned monitor 필요

관련 테스트(정적 참조, 미실행): [tests/test_review_fixes.py:146](../../../tests/test_review_fixes.py#L146), [tests/test_review_fixes.py:155](../../../tests/test_review_fixes.py#L155)

주변 회귀 후보: [tests/test_call_voice.py](../../../tests/test_call_voice.py)

### R16 — Semantic Decision / P1

- 위치·함수:
  - [iris/learning/skill_router.py:52](../../../iris/learning/skill_router.py#L52) — _app_bonus (L52–61)
  - [iris/learning/skill_router.py:64](../../../iris/learning/skill_router.py#L64) — extract_values (L64–80)
  - [iris/learning/skill_router.py:83](../../../iris/learning/skill_router.py#L83) — match_skill (L83–106)
- 활성: **조건부**; 경로 **E07**.
- 호출 경로·게이트: main_window._try_local_skill_run:4800 → match_skill
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 승인 다이얼로그 후 화면워크플로 실행 선택
- 오분류/손실 가능성: 유사명 스킬·파라미터 순서·질문형 명령 오인
- 제거/유지 근거와 대체 인터페이스: learning.list/get/run의 id/params를 모델이 선택; 기존 승인 유지

판단 조건:

- R16-C01: 실행동사 필요, 인용밖 질문 제외
- R16-C02: bigram name score+app alias bonus >=.45
- R16-C03: 인용문/~라고를 params 순서에 zip

관련 테스트(정적 참조, 미실행): [tests/test_local_skill.py:187](../../../tests/test_local_skill.py#L187)

주변 회귀 후보: [iris/learning/skill_router.py](../../../iris/learning/skill_router.py)

### R17 — Implicit Execution / P0

- 위치·함수:
  - [iris/ui/window/main_window.py:4800](../../../iris/ui/window/main_window.py#L4800) — MainWindow._try_local_skill_run (L4800–4856)
- 활성: **조건부**; 경로 **E07**.
- 호출 경로·게이트: _execute_user_turn_body:5169 → skill matcher → mgr.run_learned_workflow
- 모델 우회: 예 — 주모델의 해당 Tool Call 없이 실행한다. 보조모델 사용/승인 존재 여부는 실행 조건과 구별한다.
- 실제 부작용/영향: 승인 후 마우스/키보드 실행; 주모델 미경유
- 오분류/손실 가능성: 연결실패가 자동 행동선택 경로를 켬
- 제거/유지 근거와 대체 인터페이스: 도구 불가를 모델/사용자에게 명시; UI 스킬 실행 버튼은 유지

판단 조건:

- R17-C01: NOT(agent enabled AND online)
- R17-C02: enabled workflows 존재
- R17-C03: SkillRunDialog 수락

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [tests/test_iris_agent_background_route.py](../../../tests/test_iris_agent_background_route.py)

### R18 — Semantic Decision / P0

- 위치·함수:
  - [iris/runtime/voice_intents.py:234](../../../iris/runtime/voice_intents.py#L234) — normalize (L234–242)
  - [iris/runtime/voice_intents.py:311](../../../iris/runtime/voice_intents.py#L311) — _match_spec (L311–350)
  - [iris/runtime/voice_intents.py:353](../../../iris/runtime/voice_intents.py#L353) — match_intent (L353–377)
- 활성: **활성**; 경로 **E08**.
- 호출 경로·게이트: main_window._submit_voice_turn:7427 → _handle_voice_command:3910 → match_intent → _run_voice_intent
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 통화 수락/거절·끊기, 알림 읽기/반복/중지
- 오분류/손실 가능성: STT 오인·부정누락·비슷한 발음으로 실제 통화 제어
- 제거/유지 근거와 대체 인터페이스: 기존 액션을 typed call/alert 도구로 노출한 후 NL matcher 제거

판단 조건:

- R18-C01: 상태별 허용 intent
- R18-C02: blocker→거부
- R18-C03: exact/부분구문/keyword set
- R18-C04: 자모 유사도 .70, 통화 .75
- R18-C05: 최대점 하나 선택

관련 테스트(정적 참조, 미실행): [tests/test_call_voice.py:100](../../../tests/test_call_voice.py#L100), [tests/test_call_voice.py:105](../../../tests/test_call_voice.py#L105), [tests/test_call_voice.py:116](../../../tests/test_call_voice.py#L116), [tests/test_call_voice.py:119](../../../tests/test_call_voice.py#L119), [tests/test_call_voice.py:120](../../../tests/test_call_voice.py#L120), [tests/test_call_voice.py:126](../../../tests/test_call_voice.py#L126), [tests/test_call_voice.py:127](../../../tests/test_call_voice.py#L127), [tests/test_call_voice.py:135](../../../tests/test_call_voice.py#L135), [tests/test_call_voice.py:138](../../../tests/test_call_voice.py#L138), [tests/test_call_voice.py:68](../../../tests/test_call_voice.py#L68) (나머지는 호출 명세)

주변 회귀 후보: [tests/test_call_voice.py](../../../tests/test_call_voice.py), [tests/test_voice_turn_logic.py](../../../tests/test_voice_turn_logic.py)

### R19 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/runtime/voice_intents.py:292](../../../iris/runtime/voice_intents.py#L292) — allowed_intents (L292–299)
  - [iris/runtime/voice_intents.py:302](../../../iris/runtime/voice_intents.py#L302) — prompts_for (L302–308)
- 활성: **활성**; 경로 **E08**.
- 호출 경로·게이트: voice matcher 및 힌트/버튼 UI → allowed_intents
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 상태제약·UI 안내
- 오분류/손실 가능성: 상태제약 제거하면 불가능한 통화 실행
- 제거/유지 근거와 대체 인터페이스: 버튼/도구 authorization의 상태검사로 유지

판단 조건:

- R19-C01: ringing/active/alert_pending 상태별 가능동작

관련 테스트(정적 참조, 미실행): [tests/test_call_voice.py:147](../../../tests/test_call_voice.py#L147), [tests/test_call_voice.py:148](../../../tests/test_call_voice.py#L148), [tests/test_call_voice.py:149](../../../tests/test_call_voice.py#L149), [tests/test_call_voice.py:153](../../../tests/test_call_voice.py#L153)

주변 회귀 후보: [tests/test_call_voice.py](../../../tests/test_call_voice.py)

### R20 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/ui/window/main_window.py:7342](../../../iris/ui/window/main_window.py#L7342) — MainWindow._should_dedupe_voice_text (L7342–7353)
  - [iris/ui/window/main_window.py:7355](../../../iris/ui/window/main_window.py#L7355) — MainWindow._strip_wake_word (L7355–7365)
  - [iris/ui/window/main_window.py:7367](../../../iris/ui/window/main_window.py#L7367) — MainWindow._is_self_echo_transcript (L7367–7381)
  - [iris/ui/window/main_window.py:7410](../../../iris/ui/window/main_window.py#L7410) — MainWindow._is_voice_stop_intent (L7410–7412)
  - [iris/ui/window/main_window.py:7421](../../../iris/ui/window/main_window.py#L7421) — MainWindow._submit_voice_turn (L7421–7483)
- 활성: **활성**; 경로 **E08**.
- 호출 경로·게이트: STT → _submit_voice_turn → dispatcher
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 긴급 취소·중복방지·입력권한; 일반 작업선택 아님
- 오분류/손실 가능성: 현재 일반 명령 matcher가 echo/stop 검사보다 먼저 실행
- 제거/유지 근거와 대체 인터페이스: 긴급중단/명시적 wake·echo 유지, R18 제거 후 순서 회귀검증

판단 조건:

- R20-C01: 긴급중단 고정어
- R20-C02: 세션/시간 중복
- R20-C03: wake word 명시 설정
- R20-C04: 자기 TTS echo·barge in 상태

관련 테스트(정적 참조, 미실행): [tests/test_voice_turn_logic.py:104](../../../tests/test_voice_turn_logic.py#L104), [tests/test_voice_turn_logic.py:109](../../../tests/test_voice_turn_logic.py#L109), [tests/test_voice_turn_logic.py:111](../../../tests/test_voice_turn_logic.py#L111), [tests/test_voice_turn_logic.py:117](../../../tests/test_voice_turn_logic.py#L117), [tests/test_voice_turn_logic.py:123](../../../tests/test_voice_turn_logic.py#L123), [tests/test_voice_turn_logic.py:129](../../../tests/test_voice_turn_logic.py#L129), [tests/test_voice_turn_logic.py:135](../../../tests/test_voice_turn_logic.py#L135), [tests/test_voice_turn_logic.py:142](../../../tests/test_voice_turn_logic.py#L142), [tests/test_voice_turn_logic.py:152](../../../tests/test_voice_turn_logic.py#L152), [tests/test_voice_turn_logic.py:73](../../../tests/test_voice_turn_logic.py#L73) (나머지는 호출 명세)

주변 회귀 후보: [tests/test_voice_turn_logic.py](../../../tests/test_voice_turn_logic.py), [tests/test_voice_integration.py](../../../tests/test_voice_integration.py)

### R21 — Semantic Decision / P1

- 위치·함수:
  - [iris/ui/chat/file_write_claim.py:72](../../../iris/ui/chat/file_write_claim.py#L72) — contains_completion_claim (L72–73)
  - [iris/ui/chat/file_write_claim.py:92](../../../iris/ui/chat/file_write_claim.py#L92) — file_create_goal (L92–93)
  - [iris/ui/chat/file_write_claim.py:96](../../../iris/ui/chat/file_write_claim.py#L96) — requires_file_execution (L96–102)
  - [iris/ui/chat/file_write_claim.py:199](../../../iris/ui/chat/file_write_claim.py#L199) — settle_completion_claim (L199–225)
- 활성: **활성**; 경로 **E09**.
- 호출 경로·게이트: Sidecar:1418; runtime:116; turn_verify:50 → claims
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 완료상태/지침/자동쓰기 eligibility 결정
- 오분류/손실 가능성: 다국어/복합문·문서첨부·약속 vs 완료 혼동
- 제거/유지 근거와 대체 인터페이스: 도구결과 facts+모델의 명시적 todo 기대증거; 자연어 성공판정 제거

판단 조건:

- R21-C01: 파일/작성/생성 표현
- R21-C02: 설명/방법/예시 제외
- R21-C03: 완료표현과 실제 write 부재
- R21-C04: attachment 표식 이후 텍스트 제외

관련 테스트(정적 참조, 미실행): [iris/ui/_check_file_write_claim.py:104](../../../iris/ui/_check_file_write_claim.py#L104), [iris/ui/_check_file_write_claim.py:119](../../../iris/ui/_check_file_write_claim.py#L119), [iris/ui/_check_file_write_claim.py:126](../../../iris/ui/_check_file_write_claim.py#L126), [iris/ui/_check_file_write_claim.py:130](../../../iris/ui/_check_file_write_claim.py#L130), [iris/ui/_check_file_write_claim.py:145](../../../iris/ui/_check_file_write_claim.py#L145), [iris/ui/_check_file_write_claim.py:152](../../../iris/ui/_check_file_write_claim.py#L152), [iris/ui/_check_file_write_claim.py:153](../../../iris/ui/_check_file_write_claim.py#L153), [iris/ui/_check_file_write_claim.py:212](../../../iris/ui/_check_file_write_claim.py#L212), [iris/ui/_check_file_write_claim.py:238](../../../iris/ui/_check_file_write_claim.py#L238), [iris/ui/_check_ide_request_tools.py:39](../../../iris/ui/_check_ide_request_tools.py#L39) (나머지는 호출 명세)

주변 회귀 후보: [iris/ui/_check_file_write_claim.py](../../../iris/ui/_check_file_write_claim.py), [iris/runtime/_check_turn_verify.py](../../../iris/runtime/_check_turn_verify.py)

### R22 — Implicit Execution / P0

- 위치·함수:
  - [iris/ui/chat/file_write_claim.py:105](../../../iris/ui/chat/file_write_claim.py#L105) — named_rel_paths (L105–117)
  - [iris/ui/chat/file_write_claim.py:141](../../../iris/ui/chat/file_write_claim.py#L141) — plan_local_file_writes (L141–169)
- 활성: **활성**; 경로 **E09**.
- 호출 경로·게이트: main_window._on_chat_finished:6747 → _maybe_local_file_create_write:6662 → plan → registry.invoke(project.write_file)
- 모델 우회: 예 — 주모델의 해당 Tool Call 없이 실행한다. 보조모델 사용/승인 존재 여부는 실행 조건과 구별한다.
- 실제 부작용/영향: 모델 Tool Call 없는 파일 생성/덮어쓰기
- 오분류/손실 가능성: 인용 코드·파일나열 순서·이름단어를 실행계획으로 오인
- 제거/유지 근거와 대체 인터페이스: project.write_file/patch를 모델이 명시적으로 호출; preview 버튼 수동저장은 별개

판단 조건:

- R22-C01: 파일goal+코드펜스
- R22-C02: goal filename 없으면 assistant 단일명+단일펜스
- R22-C03: 이름/펜스 개수 같음 → zip

관련 테스트(정적 참조, 미실행): [iris/ui/_check_file_write_claim.py:154](../../../iris/ui/_check_file_write_claim.py#L154), [iris/ui/_check_file_write_claim.py:160](../../../iris/ui/_check_file_write_claim.py#L160), [iris/ui/_check_file_write_claim.py:167](../../../iris/ui/_check_file_write_claim.py#L167), [iris/ui/_check_file_write_claim.py:169](../../../iris/ui/_check_file_write_claim.py#L169), [iris/ui/_check_file_write_claim.py:174](../../../iris/ui/_check_file_write_claim.py#L174)

주변 회귀 후보: [iris/ui/_check_file_write_claim.py](../../../iris/ui/_check_file_write_claim.py)

### R23 — Semantic Decision / P1

- 위치·함수:
  - [iris/runtime/turn_verify.py:50](../../../iris/runtime/turn_verify.py#L50) — verify_file_create_turn (L50–130)
- 활성: **활성**; 경로 **E09**.
- 호출 경로·게이트: main_window._run_file_create_verify_turn:6713 → verify → auto write → verify
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 실행·완료·질문 상태를 Host가 선택
- 오분류/손실 가능성: Host Runtime 실패 시 여기까지 못 올 수 있음; 두 검증층 중복
- 제거/유지 근거와 대체 인터페이스: 구조화 결과검증은 유지, 문장 goal·fallback 실행분기 제거

판단 조건:

- R23-C01: write없음+plan → local_write/ask
- R23-C02: goal+empty/chat_only/zero tools → failover/stop
- R23-C03: sideeffect claim 거부

관련 테스트(정적 참조, 미실행): [iris/runtime/_check_tool_force.py:104](../../../iris/runtime/_check_tool_force.py#L104), [iris/runtime/_check_turn_verify.py:111](../../../iris/runtime/_check_turn_verify.py#L111), [iris/runtime/_check_turn_verify.py:123](../../../iris/runtime/_check_turn_verify.py#L123), [iris/runtime/_check_turn_verify.py:34](../../../iris/runtime/_check_turn_verify.py#L34), [iris/runtime/_check_turn_verify.py:48](../../../iris/runtime/_check_turn_verify.py#L48), [iris/runtime/_check_turn_verify.py:61](../../../iris/runtime/_check_turn_verify.py#L61), [iris/runtime/_check_turn_verify.py:72](../../../iris/runtime/_check_turn_verify.py#L72), [iris/runtime/_check_turn_verify.py:84](../../../iris/runtime/_check_turn_verify.py#L84), [iris/runtime/_check_turn_verify.py:98](../../../iris/runtime/_check_turn_verify.py#L98)

주변 회귀 후보: [iris/runtime/_check_turn_verify.py](../../../iris/runtime/_check_turn_verify.py)

### R24 — Semantic Decision / P1

- 위치·함수:
  - [iris/runtime/tool_force.py:63](../../../iris/runtime/tool_force.py#L63) — side_effect_goal (L63–67)
  - [iris/runtime/tool_force.py:99](../../../iris/runtime/tool_force.py#L99) — honesty_rejects_side_effect_success (L99–113)
- 활성: **활성**; 경로 **E09**.
- 호출 경로·게이트: turn_verify → tool_force
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 상태거부; 직접실행 없음
- 오분류/손실 가능성: 계획 설명·부정문을 실행요구로 오인
- 제거/유지 근거와 대체 인터페이스: respond payload는 응답; action 결과에만 증거 요구

판단 조건:

- R24-C01: file goal 또는 run/install 어휘
- R24-C02: 도구ok없음+respond/chat_only면 sideeffect 성공 거부

관련 테스트(정적 참조, 미실행): [iris/runtime/_check_tool_force.py:89](../../../iris/runtime/_check_tool_force.py#L89), [iris/runtime/_check_tool_force.py:90](../../../iris/runtime/_check_tool_force.py#L90), [iris/runtime/_check_tool_force.py:91](../../../iris/runtime/_check_tool_force.py#L91), [iris/runtime/_check_tool_force.py:99](../../../iris/runtime/_check_tool_force.py#L99)

주변 회귀 후보: [tests/test_hermes_tool_choice.py](../../../tests/test_hermes_tool_choice.py), [iris/runtime/_check_turn_verify.py](../../../iris/runtime/_check_turn_verify.py)

### R25 — Semantic Decision / P1

- 위치·함수:
  - [iris/ui/chat/no_toolcalls_gate.py:51](../../../iris/ui/chat/no_toolcalls_gate.py#L51) — tool_intent_utterance (L51–56)
  - [iris/ui/chat/no_toolcalls_gate.py:59](../../../iris/ui/chat/no_toolcalls_gate.py#L59) — turn_notice (L59–79)
- 활성: **활성**; 경로 **E09**.
- 호출 경로·게이트: main_window._on_chat_finished:6739 → turn_notice; _gate_chat_completion:4453 별도 미사용
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 경고/표시; 실행 없음
- 오분류/손실 가능성: 도구 불필요한 설명도 실패처럼 표시
- 제거/유지 근거와 대체 인터페이스: tool capability/실제 call count 표시만 유지

판단 조건:

- R25-C01: 검색/위키/sideeffect 표현
- R25-C02: tool_calls/tool_ok=0 → 경고

관련 테스트(정적 참조, 미실행): [iris/ui/_check_no_toolcalls_gate.py:44](../../../iris/ui/_check_no_toolcalls_gate.py#L44), [iris/ui/_check_no_toolcalls_gate.py:45](../../../iris/ui/_check_no_toolcalls_gate.py#L45), [iris/ui/_check_no_toolcalls_gate.py:46](../../../iris/ui/_check_no_toolcalls_gate.py#L46), [iris/ui/_check_no_toolcalls_gate.py:47](../../../iris/ui/_check_no_toolcalls_gate.py#L47), [iris/ui/_check_no_toolcalls_gate.py:48](../../../iris/ui/_check_no_toolcalls_gate.py#L48), [iris/ui/_check_no_toolcalls_gate.py:50](../../../iris/ui/_check_no_toolcalls_gate.py#L50), [iris/ui/_check_no_toolcalls_gate.py:59](../../../iris/ui/_check_no_toolcalls_gate.py#L59), [iris/ui/_check_no_toolcalls_gate.py:68](../../../iris/ui/_check_no_toolcalls_gate.py#L68), [iris/ui/_check_no_toolcalls_gate.py:77](../../../iris/ui/_check_no_toolcalls_gate.py#L77), [iris/ui/_check_no_toolcalls_gate.py:87](../../../iris/ui/_check_no_toolcalls_gate.py#L87)

주변 회귀 후보: [tests/test_hermes_tool_choice.py](../../../tests/test_hermes_tool_choice.py)

### R26 — Semantic Decision / P1

- 위치·함수:
  - [iris/runtime/turn_followthrough.py:84](../../../iris/runtime/turn_followthrough.py#L84) — decide_followthrough (L84–115)
  - [iris/runtime/turn_followthrough.py:118](../../../iris/runtime/turn_followthrough.py#L118) — _asks_choice (L118–121)
  - [iris/runtime/turn_followthrough.py:124](../../../iris/runtime/turn_followthrough.py#L124) — _promises_more (L124–126)
  - [iris/runtime/turn_followthrough.py:134](../../../iris/runtime/turn_followthrough.py#L134) — _wiki_save_goal (L134–137)
  - [iris/runtime/turn_followthrough.py:140](../../../iris/runtime/turn_followthrough.py#L140) — _relocate_goal (L140–143)
  - [iris/runtime/turn_followthrough.py:146](../../../iris/runtime/turn_followthrough.py#L146) — _claims_done (L146–147)
- 활성: **활성**; 경로 **E10**.
- 호출 경로·게이트: main_window._maybe_followthrough:6180 / away:6457 → synthetic turn
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 새 모델턴 자동발사, wiki.import_pages/project.write_file 지침 주입
- 오분류/손실 가능성: 문장 표현이 추가추론/변이 권한처럼 작동
- 제거/유지 근거와 대체 인터페이스: 동일 모델 tool loop 또는 명시적 todo 상태; transport한도는 유지

판단 조건:

- R26-C01: 최대8
- R26-C02: batch_saved+실패 → stop
- R26-C03: 질문/선택 → ask
- R26-C04: bulk+추가약속 → continue
- R26-C05: 이동완료 주장+증거없음 → continue
- R26-C06: wiki저장 주장+도구없음 → continue

관련 테스트(정적 참조, 미실행): [iris/runtime/turn_followthrough.py:153](../../../iris/runtime/turn_followthrough.py#L153), [iris/runtime/turn_followthrough.py:155](../../../iris/runtime/turn_followthrough.py#L155), [iris/runtime/turn_followthrough.py:156](../../../iris/runtime/turn_followthrough.py#L156), [iris/runtime/turn_followthrough.py:157](../../../iris/runtime/turn_followthrough.py#L157), [iris/runtime/turn_followthrough.py:159](../../../iris/runtime/turn_followthrough.py#L159), [iris/runtime/turn_followthrough.py:161](../../../iris/runtime/turn_followthrough.py#L161), [iris/runtime/turn_followthrough.py:163](../../../iris/runtime/turn_followthrough.py#L163), [iris/runtime/turn_followthrough.py:172](../../../iris/runtime/turn_followthrough.py#L172), [iris/runtime/turn_followthrough.py:174](../../../iris/runtime/turn_followthrough.py#L174), [iris/runtime/turn_followthrough.py:176](../../../iris/runtime/turn_followthrough.py#L176) (나머지는 호출 명세)

주변 회귀 후보: [iris/runtime/turn_followthrough.py](../../../iris/runtime/turn_followthrough.py)

### R27 — Semantic Decision / P1

- 위치·함수:
  - [iris/knowledge/wiki_claim.py:6](../../../iris/knowledge/wiki_claim.py#L6) — relocate_goal (L6–13)
  - [iris/knowledge/wiki_claim.py:16](../../../iris/knowledge/wiki_claim.py#L16) — wiki_work_goal (L16–25)
- 활성: **활성**; 경로 **E10**.
- 호출 경로·게이트: turn_followthrough helpers → wiki_claim
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 자동후속턴 조건
- 오분류/손실 가능성: 같은 정리 단어가 요약/폴더이동 혼동
- 제거/유지 근거와 대체 인터페이스: 모델 선택 + 구조화 wiki result

판단 조건:

- R27-C01: 위키+이동/정리
- R27-C02: 위키+저장/쓰기/삭제/수정

관련 테스트(정적 참조, 미실행): [iris/knowledge/wiki_claim.py:52](../../../iris/knowledge/wiki_claim.py#L52), [iris/knowledge/wiki_claim.py:54](../../../iris/knowledge/wiki_claim.py#L54), [iris/knowledge/wiki_claim.py:58](../../../iris/knowledge/wiki_claim.py#L58)

주변 회귀 후보: [iris/knowledge/wiki_claim.py](../../../iris/knowledge/wiki_claim.py)

### R28 — Legacy / Unreachable / P2

- 위치·함수:
  - [iris/knowledge/wiki_claim.py:28](../../../iris/knowledge/wiki_claim.py#L28) — settle_wiki_claim (L28–39)
- 활성: **레거시**; 경로 **E04**.
- 호출 경로·게이트: 자체 _check 외 production call 미발견
- 모델 우회: 현재 일반 제품 경로에서는 없음. 혼합된 활성 gate/공유 helper는 조건을 따로 확인한다.
- 실제 부작용/영향: 없음
- 오분류/손실 가능성: 과거 보정기라고 오인
- 제거/유지 근거와 대체 인터페이스: 참조 확인 후 삭제

판단 조건:

- R28-C01: 항상 원문 반환

관련 테스트(정적 참조, 미실행): [iris/knowledge/wiki_claim.py:45](../../../iris/knowledge/wiki_claim.py#L45), [iris/knowledge/wiki_claim.py:46](../../../iris/knowledge/wiki_claim.py#L46), [iris/knowledge/wiki_claim.py:48](../../../iris/knowledge/wiki_claim.py#L48), [iris/knowledge/wiki_claim.py:50](../../../iris/knowledge/wiki_claim.py#L50), [iris/knowledge/wiki_claim.py:51](../../../iris/knowledge/wiki_claim.py#L51), [iris/knowledge/wiki_claim.py:56](../../../iris/knowledge/wiki_claim.py#L56), [iris/knowledge/wiki_claim.py:57](../../../iris/knowledge/wiki_claim.py#L57)

주변 회귀 후보: [iris/knowledge/wiki_claim.py](../../../iris/knowledge/wiki_claim.py)

### R29 — Semantic Decision / P0

- 위치·함수:
  - [iris/engine/runtime.py:114](../../../iris/engine/runtime.py#L114) — _explicit_completion_requirement (L114–158)
- 활성: **활성**; 경로 **E11**.
- 호출 경로·게이트: _read_turn_events:1139 → requirement → ToolResult/TurnFinished
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 필수행동 결정 및 완료거부의 SSOT
- 오분류/손실 가능성: 다국어 표현차이; home/IDE 같은문장 다른기준; 요구하지않은 read
- 제거/유지 근거와 대체 인터페이스: 모델 todo/task expectation에 action/evidence 참조; Host는 사실만 검증

판단 조건:

- R29-C01: file implementation → project.write_file
- R29-C02: 명시/한국어 shell command → shell.run
- R29-C03: run/test/build 동사 → execution
- R29-C04: home에서 read+MCP → local.read_file+mcp
- R29-C05: connected service → mcp
- R29-C06: search file then read → local.search_files+local.read_file
- R29-C07: skill_view+read → skill.view
- R29-C08: exact 표현 → 문자열 일치 요구

관련 테스트(정적 참조, 미실행): [tests/test_wave19_final_recovery.py:132](../../../tests/test_wave19_final_recovery.py#L132), [tests/test_wave19_final_recovery.py:144](../../../tests/test_wave19_final_recovery.py#L144), [tests/test_wave19_final_recovery.py:252](../../../tests/test_wave19_final_recovery.py#L252)

주변 회귀 후보: [tests/test_iris_engine_runtime.py](../../../tests/test_iris_engine_runtime.py), [tests/test_iris_engine_agent_loop.py](../../../tests/test_iris_engine_agent_loop.py)

### R30 — Implicit Execution / P0

- 위치·함수:
  - [iris/engine/runtime.py:806](../../../iris/engine/runtime.py#L806) — Engine._reply_to_tool_request (L806–1084)
- 활성: **활성**; 경로 **E11**.
- 호출 경로·게이트: _read_turn_events ToolRequest → _reply_to_tool_request:994-1051 → handler(local.read_file)
- 모델 우회: 예 — 주모델의 해당 Tool Call 없이 실행한다. 보조모델 사용/승인 존재 여부는 실행 조건과 구별한다.
- 실제 부작용/영향: Host가 4096byte 파일읽기, bounded_read/result/evidence에 합성
- 오분류/손실 가능성: 모델 미선택파일 읽기; 모델행동/host회복 성과 혼합
- 제거/유지 근거와 대체 인터페이스: 파일 후보/result만 모델 반환; 모델 local.read_file call 요구

판단 조건:

- R30-C01: search+read requirement+검색 성공 유일결과 → read_file
- R30-C02: MCP성공+요청path 있으나 read없음 → read_file

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [tests/test_iris_engine_runtime.py](../../../tests/test_iris_engine_runtime.py)

### R31 — Semantic Decision / P1

- 위치·함수:
  - [iris/engine/runtime.py:161](../../../iris/engine/runtime.py#L161) — _missing_completion_evidence (L161–245)
  - [iris/engine/runtime.py:248](../../../iris/engine/runtime.py#L248) — _restore_grounded_hyphens (L248–261)
  - [iris/engine/runtime.py:1106](../../../iris/engine/runtime.py#L1106) — Engine._read_turn_events (L1106–1314)
- 활성: **활성**; 경로 **E11**.
- 호출 경로·게이트: TurnFinished:1264 → missing:1270 → failed/partial → recorder:1280
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 모델 답변 변경 및 완료상태 대체
- 오분류/손실 가능성: 파일작성 성공≠과업전체완료; paraphrase가 실패, substring이 충족으로 처리
- 제거/유지 근거와 대체 인터페이스: 증거의 실제 action/path/exit 검증만 유지; 모델 final과 host fact/status 분리

판단 조건:

- R31-C01: R29 requirement 미충족 → COMPLETION_UNVERIFIED
- R31-C02: file evidence 충족도 partial
- R31-C03: exact text 하위문자열 일치
- R31-C04: 증거문장의 hyphen 복원

관련 테스트(정적 참조, 미실행): [tests/test_wave19_final_recovery.py:134](../../../tests/test_wave19_final_recovery.py#L134), [tests/test_wave19_final_recovery.py:135](../../../tests/test_wave19_final_recovery.py#L135), [tests/test_wave19_final_recovery.py:140](../../../tests/test_wave19_final_recovery.py#L140), [tests/test_wave19_final_recovery.py:142](../../../tests/test_wave19_final_recovery.py#L142), [tests/test_wave19_final_recovery.py:254](../../../tests/test_wave19_final_recovery.py#L254), [tests/test_wave19_final_recovery.py:255](../../../tests/test_wave19_final_recovery.py#L255), [tests/test_wave19_final_recovery.py:256](../../../tests/test_wave19_final_recovery.py#L256)

주변 회귀 후보: [tests/test_iris_engine_runtime.py](../../../tests/test_iris_engine_runtime.py), [tests/test_execution_capture_v2.py](../../../tests/test_execution_capture_v2.py)

### R32 — Semantic Decision / P0

- 위치·함수:
  - [iris/engine/tool_surface.py:128](../../../iris/engine/tool_surface.py#L128) — selection_request (L128–137)
  - [iris/engine/tool_surface.py:140](../../../iris/engine/tool_surface.py#L140) — assemble_iris_model_tools (L140–263)
- 활성: **활성**; 경로 **E12**.
- 호출 경로·게이트: sidecar._install_iris_engine_tools:625-644 → assemble
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: LLM이 보기 전 도구 우선순위/가용도 변경
- 오분류/손실 가능성: 동음·부정·인용; budget 부족 시 발견 bridge 누락+deferred 소실
- 제거/유지 근거와 대체 인터페이스: 고정 최소 discovery schemas, 권한/능력/예산만으로 노출; 모델 tool_search

판단 조건:

- R32-C01: continue/계속이면 최근3 user 합침
- R32-C02: MCP source 언급 → 우선2도구
- R32-C03: shell/todo/clarify/delegate/cron/vision/tts/pdf/skill/pastchat 어휘 우선
- R32-C04: memory save/update/delete 어휘
- R32-C05: file/mail/calendar/web/wiki/code/write 도메인 가산
- R32-C06: attachments → content_extract 후보

관련 테스트(정적 참조, 미실행): [docs/code-review/wave19-hotfix/phase-02/measure.py:43](../../../docs/code-review/wave19-hotfix/phase-02/measure.py#L43), [iris/engine/_check_tool_surface.py:35](../../../iris/engine/_check_tool_surface.py#L35), [tests/test_wave17_adaptive_context.py:112](../../../tests/test_wave17_adaptive_context.py#L112), [tests/test_wave17_adaptive_context.py:120](../../../tests/test_wave17_adaptive_context.py#L120), [tests/test_wave17_adaptive_context.py:140](../../../tests/test_wave17_adaptive_context.py#L140), [tests/test_wave17_adaptive_context.py:154](../../../tests/test_wave17_adaptive_context.py#L154), [tests/test_wave17_adaptive_context.py:163](../../../tests/test_wave17_adaptive_context.py#L163), [tests/test_wave17_adaptive_context.py:183](../../../tests/test_wave17_adaptive_context.py#L183), [tests/test_wave17_adaptive_context.py:197](../../../tests/test_wave17_adaptive_context.py#L197), [tests/test_wave17_adaptive_context.py:215](../../../tests/test_wave17_adaptive_context.py#L215) (나머지는 호출 명세)

주변 회귀 후보: [tests/test_wave18_tool_surface_compact.py](../../../tests/test_wave18_tool_surface_compact.py), [iris/engine/_check_tool_surface.py](../../../iris/engine/_check_tool_surface.py)

### R33 — Technical Parsing / KEEP

- 위치·함수:
  - [iris/engine/tool_surface.py:266](../../../iris/engine/tool_surface.py#L266) — _string_list (L266–280)
  - [iris/engine/tool_surface.py:283](../../../iris/engine/tool_surface.py#L283) — _search_deferred (L283–297)
  - [iris/engine/tool_surface.py:300](../../../iris/engine/tool_surface.py#L300) — dispatch_iris_bridge (L300–389)
- 활성: **활성**; 경로 **E12**.
- 호출 경로·게이트: 모델 bridge call → dispatch → snapshot binding
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 명시적 검색/describe/call
- 오분류/손실 가능성: 도구검색 lexical ranking을 NL intent router로 혼동할 위험
- 제거/유지 근거와 대체 인터페이스: 유지; semantic preselection R32만 제거, 검색query는 모델 소유

판단 조건:

- R33-C01: 모델 tool_search query 토큰으로 ranking
- R33-C02: tool_describe/call 인자 schema와 정확한 name
- R33-C03: max_items 및 result cap

관련 테스트(정적 참조, 미실행): [iris/engine/_check_tool_surface.py:54](../../../iris/engine/_check_tool_surface.py#L54), [iris/engine/_check_tool_surface.py:61](../../../iris/engine/_check_tool_surface.py#L61), [iris/engine/_check_tool_surface.py:64](../../../iris/engine/_check_tool_surface.py#L64), [tests/test_wave17_adaptive_context.py:39](../../../tests/test_wave17_adaptive_context.py#L39), [tests/test_wave19_hotfix_phase02.py:44](../../../tests/test_wave19_hotfix_phase02.py#L44), [tests/test_wave19_hotfix_phase02.py:46](../../../tests/test_wave19_hotfix_phase02.py#L46)

주변 회귀 후보: [tests/test_wave18_tool_surface_compact.py](../../../tests/test_wave18_tool_surface_compact.py)

### R34 — Semantic Decision / P1

- 위치·함수:
  - [iris/engine/diagram_tool_nudge.py:55](../../../iris/engine/diagram_tool_nudge.py#L55) — looks_like_html_diagram_misuse (L55–70)
  - [iris/engine/diagram_tool_nudge.py:83](../../../iris/engine/diagram_tool_nudge.py#L83) — DiagramToolNudge.observe (L83–94)
  - [iris/engine/diagram_tool_nudge.py:97](../../../iris/engine/diagram_tool_nudge.py#L97) — append_hint_to_last_tool_result (L97–116)
- 활성: **활성**; 경로 **E13**.
- 호출 경로·게이트: sidecar.on_tool_complete:1380-1385 → last tool result 수정
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 추가 도구전략 지시; 직접파일쓰기 없음
- 오분류/손실 가능성: 정상 HTML개발을 잘못된 diagram으로 단정
- 제거/유지 근거와 대체 인터페이스: 도구별 schema/실제error만 반환; 일반 사용법은 describe

판단 조건:

- R34-C01: write/patch/execute 계열+html/diagram/svg/canvas
- R34-C02: 오류/execute_code 포함 패턴 두번 → hint

관련 테스트(정적 참조, 미실행): [iris/engine/_check_shell_assist_nudge.py:56](../../../iris/engine/_check_shell_assist_nudge.py#L56), [iris/engine/_check_shell_assist_nudge.py:58](../../../iris/engine/_check_shell_assist_nudge.py#L58), [iris/engine/diagram_tool_nudge.py:121](../../../iris/engine/diagram_tool_nudge.py#L121), [iris/engine/diagram_tool_nudge.py:124](../../../iris/engine/diagram_tool_nudge.py#L124), [iris/engine/diagram_tool_nudge.py:133](../../../iris/engine/diagram_tool_nudge.py#L133), [iris/engine/diagram_tool_nudge.py:135](../../../iris/engine/diagram_tool_nudge.py#L135)

주변 회귀 후보: [tests/test_iris_engine_sidecar.py](../../../tests/test_iris_engine_sidecar.py)

### R35 — Semantic Decision / P1

- 위치·함수:
  - [iris/engine/shell_assist_nudge.py:68](../../../iris/engine/shell_assist_nudge.py#L68) — result_is_shell_success (L68–86)
  - [iris/engine/shell_assist_nudge.py:89](../../../iris/engine/shell_assist_nudge.py#L89) — looks_like_shell_assist_target (L89–102)
  - [iris/engine/shell_assist_nudge.py:113](../../../iris/engine/shell_assist_nudge.py#L113) — ShellAssistNudge.observe (L113–122)
- 활성: **활성**; 경로 **E13**.
- 호출 경로·게이트: sidecar.on_tool_complete:1387-1392
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 모델 출력양식과 종료행동 유도, tool result에 지침 혼합
- 오분류/손실 가능성: 정상 stdout의 marker 문자열 충돌; bare text 성공추정
- 제거/유지 근거와 대체 인터페이스: 구조화 stdout/exitcode 유지, marker 기반 행동지침 제거

판단 조건:

- R35-C01: shell계열+IRIS_ACF_/IRIS_SHELL_ marker
- R35-C02: success/exit 판단 후 1회 stdout 인용 hint

관련 테스트(정적 참조, 미실행): [iris/engine/_check_shell_assist_nudge.py:29](../../../iris/engine/_check_shell_assist_nudge.py#L29), [iris/engine/_check_shell_assist_nudge.py:30](../../../iris/engine/_check_shell_assist_nudge.py#L30), [iris/engine/_check_shell_assist_nudge.py:31](../../../iris/engine/_check_shell_assist_nudge.py#L31), [iris/engine/_check_shell_assist_nudge.py:32](../../../iris/engine/_check_shell_assist_nudge.py#L32), [iris/engine/_check_shell_assist_nudge.py:33](../../../iris/engine/_check_shell_assist_nudge.py#L33)

주변 회귀 후보: [iris/engine/_check_shell_assist_nudge.py](../../../iris/engine/_check_shell_assist_nudge.py)

### R36 — Semantic Decision / P1

- 위치·함수:
  - [iris/engine/_sidecar_main.py:1327](../../../iris/engine/_sidecar_main.py#L1327) — _run_agent_turn (L1327–1664)
- 활성: **활성**; 경로 **E13**.
- 호출 경로·게이트: _run_agent_turn:1414-1436
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 특정 의도분류로 system instruction 변경
- 오분류/손실 가능성: 같은 요청도 benchmark/nonbenchmark 다른 지침
- 제거/유지 근거와 대체 인터페이스: 일반 도구/evidence/첨부 coverage 지침을 공통화; 조건부 의도분기 제거

판단 조건:

- R36-C01: nonbenchmark && requires_file_execution(user) → 구현 전용 policy
- R36-C02: MCP 존재 → discovery 안내 (유지)

관련 테스트(정적 참조, 미실행): [iris/engine/_check_post_turn_end_stall.py:124](../../../iris/engine/_check_post_turn_end_stall.py#L124), [iris/engine/_check_post_turn_end_stall.py:141](../../../iris/engine/_check_post_turn_end_stall.py#L141), [iris/engine/_check_post_turn_end_stall.py:161](../../../iris/engine/_check_post_turn_end_stall.py#L161), [iris/engine/_check_post_turn_end_stall.py:181](../../../iris/engine/_check_post_turn_end_stall.py#L181), [tests/test_runtime_profile_integration.py:271](../../../tests/test_runtime_profile_integration.py#L271), [tests/test_wave17_adaptive_context.py:328](../../../tests/test_wave17_adaptive_context.py#L328), [tests/test_wave17_adaptive_context.py:336](../../../tests/test_wave17_adaptive_context.py#L336), [tests/test_wave19_hotfix_phase01.py:112](../../../tests/test_wave19_hotfix_phase01.py#L112)

주변 회귀 후보: [tests/test_iris_engine_sidecar.py](../../../tests/test_iris_engine_sidecar.py)

### R37 — Semantic Decision / P1

- 위치·함수:
  - [iris/system/iris_agent_memory_nudge.py:110](../../../iris/system/iris_agent_memory_nudge.py#L110) — _nudge_block (L110–112)
  - [iris/system/iris_agent_memory_nudge.py:145](../../../iris/system/iris_agent_memory_nudge.py#L145) — ensure_memory_nudge (L145–223)
- 활성: **조건부**; 경로 **E14**.
- 호출 경로·게이트: control_sync → ensure_memory_nudge; Sidecar skip_memory=True이므로 파일존재≠적용
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 다른 Core 입구의 memory 사용 시 행동제약; sync는 디스크씀
- 오분류/손실 가능성: 사용자 목적보다 고정순서 우선, 실제 위키 bypass와 지침 모순
- 제거/유지 근거와 대체 인터페이스: 보안·도구계약만 유지, 상황판단/고정어-도구 연결 제거; sync source 함께 수정

판단 조건:

- R37-C01: v45 fixed phrase→IDE/mail/calendar/wiki/PDF/extension/image/diagram tool
- R37-C02: 버전달라지면 memory 파일 갱신

관련 테스트(정적 참조, 미실행): [iris/system/_check_product_no_iris_control_mcp.py:37](../../../iris/system/_check_product_no_iris_control_mcp.py#L37), [iris/system/_check_product_no_iris_control_mcp.py:89](../../../iris/system/_check_product_no_iris_control_mcp.py#L89), [tests/test_wave19_document_intelligence.py:71](../../../tests/test_wave19_document_intelligence.py#L71), [tests/test_wave19_document_intelligence.py:83](../../../tests/test_wave19_document_intelligence.py#L83)

주변 회귀 후보: [iris/system/iris_agent_memory_nudge.py](../../../iris/system/iris_agent_memory_nudge.py)

### R38 — Semantic Decision / P1

- 위치·함수:
  - [iris/ui/window/main_window.py:9492](../../../iris/ui/window/main_window.py#L9492) — MainWindow._chat_messages_with_project_context (L9492–9708)
- 활성: **활성**; 경로 **E14**.
- 호출 경로·게이트: _launch_chat_turn → context builder:9492
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 주모델 판단을 특정 task flow로 제한
- 오분류/손실 가능성: 불필요 질문·diagram 금지/강제; 사용자 포맷요구와 충돌
- 제거/유지 근거와 대체 인터페이스: 일반 capability 설명과 권한/결과 기준 유지, 내용별 강제순서 삭제

판단 조건:

- R38-C01: agent off tool guide
- R38-C02: 전체 시스템/연결구조 요청 → diagram 안내
- R38-C03: 단일file/bugfix/run → diagram 금지
- R38-C04: filename 없으면 항상 묻기 지침

관련 테스트(정적 참조, 미실행): [iris/browser/_check_intent.py:47](../../../iris/browser/_check_intent.py#L47), [iris/system/_check_browser_hermes_play.py:36](../../../iris/system/_check_browser_hermes_play.py#L36), [tests/browser/test_browser_intent.py:48](../../../tests/browser/test_browser_intent.py#L48), [tests/test_past_chats.py:511](../../../tests/test_past_chats.py#L511), [tests/test_past_chats.py:537](../../../tests/test_past_chats.py#L537), [tests/test_wave18_context_gui.py:15](../../../tests/test_wave18_context_gui.py#L15), [tests/test_wave18_context_gui.py:27](../../../tests/test_wave18_context_gui.py#L27), [tests/test_wave18_context_gui.py:39](../../../tests/test_wave18_context_gui.py#L39), [tests/test_wave18_context_gui.py:51](../../../tests/test_wave18_context_gui.py#L51), [tests/test_wave18_context_gui.py:63](../../../tests/test_wave18_context_gui.py#L63) (나머지는 호출 명세)

주변 회귀 후보: [tests/test_past_chats.py](../../../tests/test_past_chats.py), [tests/test_iris_engine_sidecar.py](../../../tests/test_iris_engine_sidecar.py)

### R39 — Semantic Decision / P1

- 위치·함수:
  - [vendor/iris-agent-core/agent/agent_runtime_helpers.py:3168](../../../vendor/iris-agent-core/agent/agent_runtime_helpers.py#L3168) — looks_like_codex_intermediate_ack (L3168–3322)
  - [vendor/iris-agent-core/agent/agent_runtime_helpers.py:3341](../../../vendor/iris-agent-core/agent/agent_runtime_helpers.py#L3341) — looks_like_degenerate_final (L3341–3356)
  - [vendor/iris-agent-core/agent/agent_runtime_helpers.py:3389](../../../vendor/iris-agent-core/agent/agent_runtime_helpers.py#L3389) — trailing_continue_intent (L3389–3394)
  - [vendor/iris-agent-core/agent/agent_runtime_helpers.py:3423](../../../vendor/iris-agent-core/agent/agent_runtime_helpers.py#L3423) — promoted_reasoning_announces_action (L3423–3432)
  - [vendor/iris-agent-core/agent/agent_runtime_helpers.py:3439](../../../vendor/iris-agent-core/agent/agent_runtime_helpers.py#L3439) — intent_ack_continuation_mode (L3439–3452)
- 활성: **조건부**; 경로 **E15**.
- 호출 경로·게이트: turn_final_response:194-231 → helper predicates
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 최대횟수 내 모델 재진행 결정
- 오분류/손실 가능성: 한국어/Thai/영어 편향, 짧은 올바른 답을 미완료로 오인
- 제거/유지 근거와 대체 인터페이스: 명시적 tool call/structured status만 진행; protocol malformed 복구는 유지

판단 조건:

- R39-C01: future/gerund/transition/workspace marker와 길이/질문여부
- R39-C02: 짧은 미완성문장
- R39-C03: 마지막160자 continue 뜻
- R39-C04: reasoning 마지막240자 행동예고
- R39-C05: mode auto → codex only, stall_guards 기본 True

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

### R40 — Semantic Decision / P1

- 위치·함수:
  - [vendor/iris-agent-core/agent/turn_final_response.py:71](../../../vendor/iris-agent-core/agent/turn_final_response.py#L71) — finish_text_response (L71–385)
- 활성: **조건부**; 경로 **E15**.
- 호출 경로·게이트: conversation_loop → finish_text_response → continue/break → stop gates
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 모델이 Final 낸 뒤 Host가 새 user 메시지 합성
- 오분류/손실 가능성: 가짜 사용자 지시가 trajectory에 포함; 평가 추가추론
- 제거/유지 근거와 대체 인터페이스: NL ack branches 제거; malformed transport와 빈 payload bounded repair는 구분

판단 조건:

- R40-C01: R39 조건+validtools+회복횟수<2
- R40-C02: 미완료로 판단되면 synthetic user nudge
- R40-C03: finish_reason tool_calls인데 calls없음 최대3 protocol repair (유지)

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

### R41 — Semantic Decision / P0

- 위치·함수:
  - [vendor/iris-agent-core/agent/agent_runtime_helpers.py:2591](../../../vendor/iris-agent-core/agent/agent_runtime_helpers.py#L2591) — repair_tool_call (L2591–2638)
- 활성: **활성**; 경로 **E16**.
- 호출 경로·게이트: turn_tool_validation:105 → repair → tool executor
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 요청과 다른 도구로 대체해 실제 실행 가능
- 오분류/손실 가능성: 비슷한 이름의 read/write/delete 혼동
- 제거/유지 근거와 대체 인터페이스: 명시적 동일의미 alias table만 유지, fuzzy 결과는 unknown_tool candidates로 모델 반환

판단 조건:

- R41-C01: 정확한 alias/대소문자/구분자 정규화
- R41-C02: 실패하면 get_close_matches cutoff=.7, n=1

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

### R42 — Deterministic Validation / KEEP

- 위치·함수:
  - [vendor/iris-agent-core/agent/turn_stop_gates.py:36](../../../vendor/iris-agent-core/agent/turn_stop_gates.py#L36) — _verify_on_stop_nudge (L36–50)
  - [vendor/iris-agent-core/agent/turn_stop_gates.py:53](../../../vendor/iris-agent-core/agent/turn_stop_gates.py#L53) — _pre_verify_nudge (L53–77)
  - [vendor/iris-agent-core/agent/turn_stop_gates.py:80](../../../vendor/iris-agent-core/agent/turn_stop_gates.py#L80) — _kanban_stop_nudge (L80–92)
  - [vendor/iris-agent-core/agent/turn_stop_gates.py:98](../../../vendor/iris-agent-core/agent/turn_stop_gates.py#L98) — _late_lsp_verdicts (L98–117)
- 활성: **조건부**; 경로 **E15**.
- 호출 경로·게이트: finish_text_response → apply_stop_gates
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 실제 증거/상태에 따른 추가모델 회차
- 오분류/손실 가능성: 외부 hook 자유출력은 별도 정책 점검; 상태검사를 의미분류로 오인
- 제거/유지 근거와 대체 인터페이스: Host 증거·상태·한도 유지; 자동 테스트실행 아닌 explicit model call로 이어짐

판단 조건:

- R42-C01: verify_on_stop 기본 False+실제edit ledger
- R42-C02: 등록 pre-verify hook/max 재시도
- R42-C03: kanban 실제 terminal state
- R42-C04: LSP 실제 진단

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

### R43 — Semantic Decision / P1

- 위치·함수:
  - [vendor/iris-agent-core/agent/memory_provider.py:75](../../../vendor/iris-agent-core/agent/memory_provider.py#L75) — is_trivial_prompt (L75–81)
- 활성: **조건부**; 경로 **E14**.
- 호출 경로·게이트: run_agent:916; turn_context:931; IRIS sidecar skip_memory=True
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 검색 컨텍스트 배제
- 오분류/손실 가능성: 짧은 중요 질문 오분류; 별도 Core entry만 적용
- 제거/유지 근거와 대체 인터페이스: 주모델 memory.search; 사용자 명시 config preload는 별개

판단 조건:

- R43-C01: slash/hi/thanks/continue 등 regex → recall 생략

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

### R44 — Implicit Execution / P1

- 위치·함수:
  - [vendor/iris-agent-core/agent/skill_preprocessing.py:47](../../../vendor/iris-agent-core/agent/skill_preprocessing.py#L47) — run_inline_shell (L47–86)
  - [vendor/iris-agent-core/agent/skill_preprocessing.py:89](../../../vendor/iris-agent-core/agent/skill_preprocessing.py#L89) — expand_inline_shell (L89–96)
  - [vendor/iris-agent-core/agent/skill_preprocessing.py:142](../../../vendor/iris-agent-core/agent/skill_preprocessing.py#L142) — preprocess_skill_content (L142–156)
- 활성: **조건부**; 경로 **E17**.
- 호출 경로·게이트: Core skill_view/plugin/skill_commands → preprocess; IRIS native skill.view는 텍스트읽기만
- 모델 우회: 예 — 주모델의 해당 Tool Call 없이 실행한다. 보조모델 사용/승인 존재 여부는 실행 조건과 구별한다.
- 실제 부작용/영향: skill 읽기만으로 shell 실행 가능; 현재 config 명시없음/기본 off
- 오분류/손실 가능성: 문서로드와 실행권한 혼합; trust source 확인 중요
- 제거/유지 근거와 대체 인터페이스: 템플릿치환 유지, shell은 주모델 명시적 호출/승인

판단 조건:

- R44-C01: inline_shell config=True & community 아닌 skill
- R44-C02: !`cmd` → subprocess

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

### R45 — Semantic Decision / P1

- 위치·함수:
  - [iris/system/github_extension_install.py:114](../../../iris/system/github_extension_install.py#L114) — parse_extension_request (L114–137)
  - [iris/system/github_extension_install.py:1176](../../../iris/system/github_extension_install.py#L1176) — _readme_requires_dir (L1176–1183)
- 활성: **조건부**; 경로 **E05**.
- 호출 경로·게이트: main_window._try_local_extension_install → parser; installer→requires_dir
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 새설치 여부/인자요구 결정
- 오분류/손실 가능성: 설치 방법 질문 오인; README 일반설명을 schema로 취급
- 제거/유지 근거와 대체 인터페이스: extension.install_github 명시 요청, needs_input typed field; prose heuristic을 기본실행 근거로 쓰지 않음

판단 조건:

- R45-C01: GitHub URL+install/connect 단어 → kind auto/mcp/skill
- R45-C02: README 문구로 directory 필요 추정

관련 테스트(정적 참조, 미실행): [iris/system/_check_github_extension_install.py:107](../../../iris/system/_check_github_extension_install.py#L107), [iris/system/_check_github_extension_install.py:109](../../../iris/system/_check_github_extension_install.py#L109), [iris/system/_check_github_extension_install.py:111](../../../iris/system/_check_github_extension_install.py#L111), [iris/system/_check_github_extension_install.py:115](../../../iris/system/_check_github_extension_install.py#L115)

주변 회귀 후보: [iris/system/_check_github_extension_install.py](../../../iris/system/_check_github_extension_install.py)

### R46 — Technical Parsing / KEEP

- 위치·함수:
  - [iris/system/github_extension_install.py:140](../../../iris/system/github_extension_install.py#L140) — parse_secret_reply (L140–162)
  - [iris/system/github_extension_install.py:165](../../../iris/system/github_extension_install.py#L165) — parse_dir_reply (L165–179)
  - [iris/system/github_extension_install.py:1018](../../../iris/system/github_extension_install.py#L1018) — _mcp_specs (L1018–1054)
  - [iris/system/github_extension_install.py:1144](../../../iris/system/github_extension_install.py#L1144) — _spec_from_readme (L1144–1173)
  - [iris/system/github_extension_install.py:1186](../../../iris/system/github_extension_install.py#L1186) — _spec_from_block (L1186–1208)
- 활성: **조건부**; 경로 **E05**.
- 호출 경로·게이트: 명시적 extension.install_github / pending installer → parser
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 승인된 설치의 설정 파싱; 네트워크/설치는 handler
- 오분류/손실 가능성: 문법 파싱만으로 승인된 설치라고 간주하면 위험
- 제거/유지 근거와 대체 인터페이스: 기존 검증 유지; README 후보는 concrete preview/approval과 결합

판단 조건:

- R46-C01: pending secure reply parsing
- R46-C02: manifest/server/package 우선
- R46-C03: README 유일 npx/uvx+allowlisted args
- R46-C04: shell only README 거부

관련 테스트(정적 참조, 미실행): [iris/system/_check_github_extension_install.py:338](../../../iris/system/_check_github_extension_install.py#L338)

주변 회귀 후보: [iris/system/_check_github_extension_install.py](../../../iris/system/_check_github_extension_install.py)

### R47 — Semantic Decision / P1

- 위치·함수:
  - [iris/system/project_ops.py:75](../../../iris/system/project_ops.py#L75) — find_similar_projects (L75–143)
  - [iris/system/project_ops.py:146](../../../iris/system/project_ops.py#L146) — pick_similar_project (L146–169)
- 활성: **활성**; 경로 **E18**.
- 호출 경로·게이트: control_actions/project.py:943 → project.open_similar → pick
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 모델이 query를 지정해도 Host가 폴더 선택/열기
- 오분류/손실 가능성: 프로젝트 브랜드 하드코딩, 유사폴더 잘못 열기
- 제거/유지 근거와 대체 인터페이스: 일반 검색ranking 유지; 특수boost 제거, candidates 후 명시적 ide.open_folder path

판단 조건:

- R47-C01: SequenceMatcher/토큰 겹침 ranking
- R47-C02: iris light → -main .98, 다른 iris .34
- R47-C03: top>=.55, margin>=.08 또는 force

관련 테스트(정적 참조, 미실행): [iris/ui/_check_ide_scenarios_v2.py:101](../../../iris/ui/_check_ide_scenarios_v2.py#L101)

주변 회귀 후보: [iris/system/project_ops.py](../../../iris/system/project_ops.py)

### R48 — Legacy / Unreachable / P2

- 위치·함수:
  - [iris/system/project_ops.py:330](../../../iris/system/project_ops.py#L330) — is_run_request (L330–332)
  - [iris/system/project_ops.py:446](../../../iris/system/project_ops.py#L446) — default_generated_rel_path (L446–449)
- 활성: **레거시**; 경로 **E19**.
- 호출 경로·게이트: main_window._try_reveal_local_vibe_code:7007; pending prompt 항상 빈값
- 모델 우회: 현재 일반 제품 경로에서는 없음. 혼합된 활성 gate/공유 helper는 조건을 따로 확인한다.
- 실제 부작용/영향: 현재 정상 GUI에서 없음; 재활성 시 쓰기/실행
- 오분류/손실 가능성: 죽은경로의 과거테스트가 현행활성 증거처럼 보임
- 제거/유지 근거와 대체 인터페이스: 호출/상태 생산자 확인 후 제거

판단 조건:

- R48-C01: 실행/출력/run/execute/print
- R48-C02: 기본 iris_generated+suffix

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [iris/ui/_check_chat_render_ide_trigger.py](../../../iris/ui/_check_chat_render_ide_trigger.py)

### R49 — Legacy / Unreachable / P2

- 위치·함수:
  - [iris/ui/chat/name_plan.py:133](../../../iris/ui/chat/name_plan.py#L133) — infer_english_stem (L133–159)
  - [iris/ui/chat/name_plan.py:162](../../../iris/ui/chat/name_plan.py#L162) — resolve_create_rel_path (L162–188)
- 활성: **레거시**; 경로 **E19**.
- 호출 경로·게이트: resolve_create_rel_path production caller 미발견
- 모델 우회: 현재 일반 제품 경로에서는 없음. 혼합된 활성 gate/공유 helper는 조건을 따로 확인한다.
- 실제 부작용/영향: 현재 없음
- 오분류/손실 가능성: 자동명명 코드와 live 기능 혼동
- 제거/유지 근거와 대체 인터페이스: 모델 path 인자 사용; RelPath 안전검사 별도 유지

판단 조건:

- R49-C01: 테트리스/구구단 등 고정이름
- R49-C02: latin→한글romanization→code identifier→script
- R49-C03: goal/assistant filename 우선

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [iris/ui/chat/name_plan.py](../../../iris/ui/chat/name_plan.py)

### R50 — Legacy / Unreachable / P2

- 위치·함수:
  - [iris/ui/chat/file_write_claim.py:228](../../../iris/ui/chat/file_write_claim.py#L228) — image_write_request (L228–231)
  - [iris/ui/chat/file_write_claim.py:278](../../../iris/ui/chat/file_write_claim.py#L278) — prepare_image_code_pipe (L278–312)
  - [iris/ui/chat/file_write_claim.py:327](../../../iris/ui/chat/file_write_claim.py#L327) — commit_extracted_code (L327–341)
  - [iris/ui/chat/file_write_claim.py:344](../../../iris/ui/chat/file_write_claim.py#L344) — apply_image_code_pipe (L344–382)
- 활성: **레거시**; 경로 **E19**.
- 호출 경로·게이트: main_window._handle_image_code_pipe:4494 returns False; tests에서는 호출
- 모델 우회: 현재 일반 제품 경로에서는 없음. 혼합된 활성 gate/공유 helper는 조건을 따로 확인한다.
- 실제 부작용/영향: 일반 자연어 pipeline 비활성; 별도 explicit image-code tool은 살아있음
- 오분류/손실 가능성: 공유 extraction helper까지 삭제하면 실제도구 손실
- 제거/유지 근거와 대체 인터페이스: dead pipeline만 제거; project.write_image_code와 vision/content_extract 유지

판단 조건:

- R50-C01: image+write 키워드
- R50-C02: 열린 editor 정확히1개
- R50-C03: 추출code → editor write

관련 테스트(정적 참조, 미실행): [iris/ui/_check_file_write_claim.py:272](../../../iris/ui/_check_file_write_claim.py#L272), [iris/ui/_check_file_write_claim.py:301](../../../iris/ui/_check_file_write_claim.py#L301), [iris/ui/_check_file_write_claim.py:318](../../../iris/ui/_check_file_write_claim.py#L318), [iris/ui/_check_file_write_claim.py:333](../../../iris/ui/_check_file_write_claim.py#L333), [iris/ui/_check_file_write_claim.py:346](../../../iris/ui/_check_file_write_claim.py#L346)

주변 회귀 후보: [iris/ui/_check_file_write_claim.py](../../../iris/ui/_check_file_write_claim.py)

### R51 — Legacy / Unreachable / P2

- 위치·함수:
  - [iris/knowledge/answer_grounding.py:114](../../../iris/knowledge/answer_grounding.py#L114) — material_from_history (L114–127)
  - [iris/knowledge/answer_grounding.py:130](../../../iris/knowledge/answer_grounding.py#L130) — settle_grounded_answer (L130–142)
- 활성: **레거시+파싱**; 경로 **E01**.
- 호출 경로·게이트: settle 과거 entry; history parser R01에서 자료확인
- 모델 우회: 현재 일반 제품 경로에서는 없음. 혼합된 활성 gate/공유 helper는 조건을 따로 확인한다.
- 실제 부작용/영향: settle 부작용 없음, parser 기술처리
- 오분류/손실 가능성: 동일모듈을 통삭제하면 자료파싱 손실
- 제거/유지 근거와 대체 인터페이스: passthrough만 제거 검토; marker parsing 유지

판단 조건:

- R51-C01: settle은 원문 그대로
- R51-C02: 이력 자료 marker 블록 추출

관련 테스트(정적 참조, 미실행): [iris/knowledge/answer_grounding.py:167](../../../iris/knowledge/answer_grounding.py#L167), [iris/knowledge/answer_grounding.py:180](../../../iris/knowledge/answer_grounding.py#L180), [iris/knowledge/answer_grounding.py:193](../../../iris/knowledge/answer_grounding.py#L193), [iris/knowledge/answer_grounding.py:213](../../../iris/knowledge/answer_grounding.py#L213)

주변 회귀 후보: [tests/test_past_chats.py](../../../tests/test_past_chats.py)

### R52 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/ui/chat/file_write_claim.py:76](../../../iris/ui/chat/file_write_claim.py#L76) — turn_write_evidence (L76–89)
  - [iris/ui/chat/file_write_claim.py:172](../../../iris/ui/chat/file_write_claim.py#L172) — verified_write_path (L172–186)
- 활성: **활성**; 경로 **E09**.
- 호출 경로·게이트: turn_verify / UI tool event → evidence
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 실제파일검사; 텍스트 성공을 믿지 않아야 함
- 오분류/손실 가능성: 표시용 tool_written은 Host ledger와 강도 다름
- 제거/유지 근거와 대체 인터페이스: HostEvidenceLedger와 실제 stat/hash로 통일, 권한/path 유지

판단 조건:

- R52-C01: ok/path/on_disk/content_match 확인
- R52-C02: path없으면 tool_written boolean fallback

관련 테스트(정적 참조, 미실행): [iris/ui/_check_file_write_claim.py:101](../../../iris/ui/_check_file_write_claim.py#L101), [iris/ui/_check_file_write_claim.py:112](../../../iris/ui/_check_file_write_claim.py#L112), [iris/ui/_check_file_write_claim.py:189](../../../iris/ui/_check_file_write_claim.py#L189), [iris/ui/_check_file_write_claim.py:193](../../../iris/ui/_check_file_write_claim.py#L193), [iris/ui/_check_file_write_claim.py:204](../../../iris/ui/_check_file_write_claim.py#L204), [iris/ui/_check_file_write_claim.py:206](../../../iris/ui/_check_file_write_claim.py#L206), [iris/ui/_check_file_write_claim.py:237](../../../iris/ui/_check_file_write_claim.py#L237), [iris/ui/_check_file_write_claim.py:240](../../../iris/ui/_check_file_write_claim.py#L240), [iris/ui/_check_file_write_claim.py:255](../../../iris/ui/_check_file_write_claim.py#L255)

주변 회귀 후보: [iris/ui/_check_file_write_claim.py](../../../iris/ui/_check_file_write_claim.py)

### R53 — Technical Parsing / KEEP

- 위치·함수:
  - [iris/runtime/tool_force.py:40](../../../iris/runtime/tool_force.py#L40) — tool_activity (L40–56)
  - [iris/runtime/tool_force.py:59](../../../iris/runtime/tool_force.py#L59) — is_exit_tool_name (L59–60)
  - [iris/runtime/tool_force.py:70](../../../iris/runtime/tool_force.py#L70) — unwrap_respond_payload (L70–91)
  - [iris/runtime/tool_force.py:94](../../../iris/runtime/tool_force.py#L94) — exit_tool_only (L94–96)
- 활성: **활성**; 경로 **E09**.
- 호출 경로·게이트: GUI tool progress/turn verifier
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 표시·프로토콜 파싱
- 오분류/손실 가능성: 표시문자열을 성공증거로 승격하면 위조 가능
- 제거/유지 근거와 대체 인터페이스: 파싱은 UI만; success는 structured event

판단 조건:

- R53-C01: activity display line 파싱
- R53-C02: respond/chat_only 구분
- R53-C03: json payload unwrap

관련 테스트(정적 참조, 미실행): [iris/engine/_check_tool_use_line.py:56](../../../iris/engine/_check_tool_use_line.py#L56), [iris/engine/_check_tool_use_line.py:62](../../../iris/engine/_check_tool_use_line.py#L62), [iris/engine/_check_tool_use_line.py:67](../../../iris/engine/_check_tool_use_line.py#L67), [iris/engine/_check_tool_use_line.py:71](../../../iris/engine/_check_tool_use_line.py#L71), [iris/runtime/_check_tool_force.py:86](../../../iris/runtime/_check_tool_force.py#L86)

주변 회귀 후보: [tests/test_hermes_tool_choice.py](../../../tests/test_hermes_tool_choice.py)

### R54 — Technical Parsing / KEEP

- 위치·함수:
  - [iris/runtime/turn_followthrough.py:65](../../../iris/runtime/turn_followthrough.py#L65) — counts_as_tool_ok (L65–81)
- 활성: **활성**; 경로 **E10**.
- 호출 경로·게이트: tool_force/tool progress/wiki_turn → counts
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 성공 카운트, R26의 재진행 gate에 영향
- 오분류/손실 가능성: 실제결과와 표시문자열 불일치
- 제거/유지 근거와 대체 인터페이스: 표시용으로만 남기거나 structured ToolFinished로 교체

판단 조건:

- R54-C01: 문자열 ' ok'
- R54-C02: respond/chat_only/running/native terminal 제외

관련 테스트(정적 참조, 미실행): [iris/runtime/_check_tool_force.py:93](../../../iris/runtime/_check_tool_force.py#L93), [iris/runtime/_check_tool_force.py:94](../../../iris/runtime/_check_tool_force.py#L94), [iris/runtime/turn_followthrough.py:194](../../../iris/runtime/turn_followthrough.py#L194), [iris/runtime/turn_followthrough.py:195](../../../iris/runtime/turn_followthrough.py#L195), [iris/runtime/turn_followthrough.py:196](../../../iris/runtime/turn_followthrough.py#L196), [iris/runtime/turn_followthrough.py:197](../../../iris/runtime/turn_followthrough.py#L197), [iris/runtime/turn_followthrough.py:198](../../../iris/runtime/turn_followthrough.py#L198), [iris/runtime/turn_followthrough.py:199](../../../iris/runtime/turn_followthrough.py#L199), [iris/runtime/turn_followthrough.py:200](../../../iris/runtime/turn_followthrough.py#L200), [iris/runtime/turn_followthrough.py:201](../../../iris/runtime/turn_followthrough.py#L201) (나머지는 호출 명세)

주변 회귀 후보: [iris/runtime/turn_followthrough.py](../../../iris/runtime/turn_followthrough.py)

### R55 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/system/iris_agent_tool_choice.py:199](../../../iris/system/iris_agent_tool_choice.py#L199) — apply_iris_agent_tool_choice_overlay (L199–226)
  - [iris/system/iris_agent_tool_choice.py:306](../../../iris/system/iris_agent_tool_choice.py#L306) — iris_tool_force_policy (L306–317)
- 활성: **활성**; 경로 **E12**.
- 호출 경로·게이트: agent_runtime baseline overlay → tool_choice; runtime policy snapshot
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 환경설정/설치파일 동기화, 사용자 요청 의미 미분류
- 오분류/손실 가능성: required 자체를 의미라우터로 잘못 제거하면 protocol변경
- 제거/유지 근거와 대체 인터페이스: generic required+respond 선택 유지 가능; semantic force와 분리

판단 조건:

- R55-C01: provider capability/config required/auto
- R55-C02: overlay marker/version
- R55-C03: endpoint400 unsupported → demotion 별도

관련 테스트(정적 참조, 미실행): [iris/runtime/_check_tool_force.py:23](../../../iris/runtime/_check_tool_force.py#L23)

주변 회귀 후보: [tests/test_hermes_tool_choice.py](../../../tests/test_hermes_tool_choice.py), [tests/test_iris_engine_install.py](../../../tests/test_iris_engine_install.py)

### R56 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/runtime/agent_local_gate.py:6](../../../iris/runtime/agent_local_gate.py#L6) — iris_agent_owns_local_intents (L6–8)
- 활성: **활성**; 경로 **E05**.
- 호출 경로·게이트: main_window backend gates
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 모드판정 자체 부작용 없음
- 오분류/손실 가능성: 호출한 NL 인터셉트가 문제, bool검사 자체 아님
- 제거/유지 근거와 대체 인터페이스: 연결/능력 UI 유지; NL분기 제거 후 dead gate 정리

판단 조건:

- R56-C01: agent_enabled bool

관련 테스트(정적 참조, 미실행): [iris/browser/_check_intent.py:133](../../../iris/browser/_check_intent.py#L133), [iris/browser/_check_intent.py:134](../../../iris/browser/_check_intent.py#L134), [iris/ui/_check_agent_turn_tools.py:28](../../../iris/ui/_check_agent_turn_tools.py#L28), [iris/ui/_check_agent_turn_tools.py:29](../../../iris/ui/_check_agent_turn_tools.py#L29), [tests/browser/test_browser_intent.py:64](../../../tests/browser/test_browser_intent.py#L64), [tests/browser/test_browser_intent.py:65](../../../tests/browser/test_browser_intent.py#L65)

주변 회귀 후보: [tests/test_iris_agent_background_route.py](../../../tests/test_iris_agent_background_route.py)

### R57 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/runtime/user_turn_dispatcher.py:61](../../../iris/runtime/user_turn_dispatcher.py#L61) — UserTurnDispatcher.submit (L61–88)
  - [iris/runtime/user_turn_dispatcher.py:90](../../../iris/runtime/user_turn_dispatcher.py#L90) — UserTurnDispatcher.finish_active_turn (L90–106)
  - [iris/runtime/user_turn_dispatcher.py:129](../../../iris/runtime/user_turn_dispatcher.py#L129) — UserTurnDispatcher._enqueue (L129–141)
  - [iris/runtime/user_turn_dispatcher.py:143](../../../iris/runtime/user_turn_dispatcher.py#L143) — UserTurnDispatcher._promote (L143–149)
- 활성: **활성**; 경로 **E00**.
- 호출 경로·게이트: 텍스트/음성 → dispatcher signal → main_window._execute_user_turn
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 큐/격리·드롭·취소
- 오분류/손실 가능성: dispatcher라는 이름만으로 의미라우터라고 오판
- 제거/유지 근거와 대체 인터페이스: 그대로 유지; task분류 추가 금지

판단 조건:

- R57-C01: 빈입력/첨부
- R57-C02: session active
- R57-C03: max_concurrent/max_pending
- R57-C04: turn_id 일치

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [tests/test_user_turn_dispatcher.py](../../../tests/test_user_turn_dispatcher.py)

### R58 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/runtime/todo_evidence_ledger.py:34](../../../iris/runtime/todo_evidence_ledger.py#L34) — HostEvidenceLedger.mint (L34–46)
  - [iris/runtime/todo_evidence_ledger.py:57](../../../iris/runtime/todo_evidence_ledger.py#L57) — HostEvidenceLedger.verify (L57–78)
  - [iris/runtime/todo_evidence_ledger.py:80](../../../iris/runtime/todo_evidence_ledger.py#L80) — HostEvidenceLedger.consume (L80–83)
  - [iris/runtime/todo_evidence_ledger.py:85](../../../iris/runtime/todo_evidence_ledger.py#L85) — HostEvidenceLedger._checked (L85–95)
- 활성: **활성**; 경로 **E11**.
- 호출 경로·게이트: 실제도구 결과 → HostEvidenceLedger → todo host completion
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 검증/상태변경
- 오분류/손실 가능성: 자유문장 증거 허용 시 forged completion
- 제거/유지 근거와 대체 인터페이스: 유지; semantic task success와 실제도구 facts 분리

판단 조건:

- R58-C01: host minted opaque token
- R58-C02: kind/detail/action/session/item 일치
- R58-C03: replay consumed 금지

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [iris/runtime/_check_turn_todo_evidence.py](../../../iris/runtime/_check_turn_todo_evidence.py)

### R59 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/system/control_surface.py:342](../../../iris/system/control_surface.py#L342) — ActionRegistry.invoke (L342–397)
- 활성: **활성**; 경로 **E20**.
- 호출 경로·게이트: 모델 tool → ActionRegistry.invoke → handler
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 승인후 실제작업
- 오분류/손실 가능성: 이름 fuzzy와 NL bypass를 제거하되 이 보호층 보존
- 제거/유지 근거와 대체 인터페이스: 재사용, 미호출 행동을 여기서 자동생성하지 않음

판단 조건:

- R59-C01: 정확한 registered action
- R59-C02: approval risk+UI
- R59-C03: fingerprint scope grant/consume

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [tests/test_iris_engine_approval.py](../../../tests/test_iris_engine_approval.py)

### R60 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/mcp/native_manager.py:189](../../../iris/mcp/native_manager.py#L189) — NativeMCPManager.invoke_binding (L189–255)
  - [iris/mcp/native_manager.py:492](../../../iris/mcp/native_manager.py#L492) — _validate_arguments (L492–508)
  - [iris/mcp/native_manager.py:511](../../../iris/mcp/native_manager.py#L511) — _operate (L511–594)
- 활성: **활성**; 경로 **E20**.
- 호출 경로·게이트: sidecar binding → engine → MCP manager → SDK call
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: MCP 실제실행
- 오분류/손실 가능성: 연결재시도와 의미복구 혼동 금지; schema drift
- 제거/유지 근거와 대체 인터페이스: 그대로 유지, 실패를 structured result로 모델 반환

판단 조건:

- R60-C01: binding/config/schema fingerprint
- R60-C02: 승인후 재검증
- R60-C03: jsonschema without remote refs
- R60-C04: cancel/registered server

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [iris/mcp/_check_schema_refuse_after_approval.py](../../../iris/mcp/_check_schema_refuse_after_approval.py), [iris/mcp/_check_multiserver_reconnect.py](../../../iris/mcp/_check_multiserver_reconnect.py)

### R61 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/engine/tool_error_budget.py:49](../../../iris/engine/tool_error_budget.py#L49) — ToolErrorBudget.observe (L49–68)
- 활성: **활성**; 경로 **E13**.
- 호출 경로·게이트: sidecar tool complete:1394 → hard_cancel
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 무한실행 중단
- 오분류/손실 가능성: 실패원인에 따른 task의미판단 아님
- 제거/유지 근거와 대체 인터페이스: 유지; 정규화된 error result 사용

판단 조건:

- R61-C01: 동일tool+args+error3회
- R61-C02: 총error10회

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [iris/engine/tool_error_budget.py](../../../iris/engine/tool_error_budget.py)

### R62 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/knowledge/pdf_export.py:126](../../../iris/knowledge/pdf_export.py#L126) — verify_pdf_file (L126–141)
  - [iris/knowledge/pdf_export.py:151](../../../iris/knowledge/pdf_export.py#L151) — save_pdf (L151–259)
- 활성: **활성**; 경로 **E05**.
- 호출 경로·게이트: note.export_pdf handler → save_pdf → verify_pdf_file
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 명시 도구의 실제파일생성 검증
- 오분류/손실 가능성: 의도탐지와 같은파일이라 전부제거하면 손실
- 제거/유지 근거와 대체 인터페이스: 유지; 실패를 success로 바꾸지 않음

판단 조건:

- R62-C01: 실제 PDF 존재/크기/header 검증
- R62-C02: 쓰기 실패 반환

관련 테스트(정적 참조, 미실행): [iris/ui/_check_agent_turn_tools.py:88](../../../iris/ui/_check_agent_turn_tools.py#L88), [iris/ui/_check_pdf_export.py:33](../../../iris/ui/_check_pdf_export.py#L33), [iris/ui/_check_pdf_export.py:38](../../../iris/ui/_check_pdf_export.py#L38), [iris/ui/_check_pdf_export.py:43](../../../iris/ui/_check_pdf_export.py#L43), [iris/ui/_check_pdf_export.py:47](../../../iris/ui/_check_pdf_export.py#L47), [iris/ui/_check_pdf_export.py:52](../../../iris/ui/_check_pdf_export.py#L52), [iris/ui/_check_pdf_export.py:56](../../../iris/ui/_check_pdf_export.py#L56), [iris/ui/_check_pdf_export.py:60](../../../iris/ui/_check_pdf_export.py#L60), [iris/ui/_check_pdf_export.py:65](../../../iris/ui/_check_pdf_export.py#L65), [iris/ui/_check_pdf_export.py:71](../../../iris/ui/_check_pdf_export.py#L71) (나머지는 호출 명세)

주변 회귀 후보: [iris/ui/_check_pdf_export.py](../../../iris/ui/_check_pdf_export.py)

### R63 — Technical Parsing / KEEP

- 위치·함수:
  - [iris/runtime/attachment_context.py:235](../../../iris/runtime/attachment_context.py#L235) — query_terms (L235–245)
  - [iris/runtime/attachment_context.py:285](../../../iris/runtime/attachment_context.py#L285) — _relevant_chunks (L285–300)
- 활성: **활성**; 경로 **E02**.
- 호출 경로·게이트: 명시첨부 prepare → chunk preview
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 이미 허용된 첨부 내용선별
- 오분류/손실 가능성: 특수언어 mapping 편향; preview≠전체문서
- 제거/유지 근거와 대체 인터페이스: 일반 ranking/coverage/예산 유지; 하드코딩 expansion 제거 또는 일반검색으로 대체

판단 조건:

- R63-C01: query lexical ranking
- R63-C02: 로그인→login/signin/authenticate 특수 expansion
- R63-C03: bounded relevant chunks

관련 테스트(정적 참조, 미실행): [iris/ui/_check_chip_pdf_enrich.py:137](../../../iris/ui/_check_chip_pdf_enrich.py#L137)

주변 회귀 후보: [tests/test_wave19_document_intelligence.py](../../../tests/test_wave19_document_intelligence.py)

### R64 — Semantic Decision / P2

- 위치·함수:
  - [services/voice_runtime/tone_router.py:156](../../../services/voice_runtime/tone_router.py#L156) — classify_text_tone (L156–178)
- 활성: **활성**; 경로 **E21**.
- 호출 경로·게이트: tts_service:209 → classify_text_tone
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: TTS 어조 선택만, 작업도구/권한 변화 없음
- 오분류/손실 가능성: 음성표현 오분류; task라우터와 위험도 다름
- 제거/유지 근거와 대체 인터페이스: Phase03 선택적 model tone metadata; 기존 TTS기능 보존, P2

판단 조건:

- R64-C01: 경고어>물음표>나열표현>숫자2회/path>120자 길이

관련 테스트(정적 참조, 미실행): [tests/test_tone_router.py:106](../../../tests/test_tone_router.py#L106), [tests/test_tone_router.py:79](../../../tests/test_tone_router.py#L79), [tests/test_tone_router.py:84](../../../tests/test_tone_router.py#L84), [tests/test_tone_router.py:89](../../../tests/test_tone_router.py#L89), [tests/test_tone_router.py:93](../../../tests/test_tone_router.py#L93), [tests/test_tone_router.py:94](../../../tests/test_tone_router.py#L94)

주변 회귀 후보: [tests/test_voice_profile.py](../../../tests/test_voice_profile.py), [tests/test_voice_effects.py](../../../tests/test_voice_effects.py)

### R65 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/storage/execution_history.py:174](../../../iris/storage/execution_history.py#L174) — ExecutionHistory.event (L174–202)
  - [iris/storage/execution_history.py:204](../../../iris/storage/execution_history.py#L204) — ExecutionHistory.finish (L204–219)
  - [iris/storage/execution_history.py:211](../../../iris/storage/execution_history.py#L211) — ExecutionHistory.finish.finish (L211–218)
- 활성: **활성**; 경로 **E22**.
- 호출 경로·게이트: main_window._finish_execution_run:5711 (worker partial/unverified 반영) → history.finish
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 로그/아티팩트 저장
- 오분류/손실 가능성: foreground UI verifier 전에 final 저장되어 후수정과 어긋날 가능성
- 제거/유지 근거와 대체 인터페이스: 원시모델응답/Host변환/검증/최종UI 단계와 origin 명확히 기록

판단 조건:

- R65-C01: recording_enabled
- R65-C02: sanitize
- R65-C03: storage budget
- R65-C04: terminal status 허용

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [tests/test_execution_history_v2.py](../../../tests/test_execution_history_v2.py), [tests/test_execution_capture_v2.py](../../../tests/test_execution_capture_v2.py)

### R66 — Technical Parsing / KEEP

- 위치·함수:
  - [iris/benchmark/agent_worker.py:11](../../../iris/benchmark/agent_worker.py#L11) — main (L11–60)
- 활성: **활성**; 경로 **E23**.
- 호출 경로·게이트: providers.LocalSession.iris → agent_worker → sidecar._run_agent_turn 직접
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 평가도구 transport, GUI/engine.runtime 우회
- 오분류/손실 가능성: GUI와 benchmark경로 동일하다고 오판
- 제거/유지 근거와 대체 인터페이스: 변환/공식채점 유지; 의미회복 개입별 manifest/trace 기록

판단 조건:

- R66-C01: benchmark=True
- R66-C02: isolated home
- R66-C03: auto tool_choice
- R66-C04: save_trajectories=False

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [tests/test_wave19_benchmark_provider.py](../../../tests/test_wave19_benchmark_provider.py)

### R67 — Deterministic Validation / KEEP

- 위치·함수:
  - [vendor/iris-agent-core/agent/verification_evidence.py:551](../../../vendor/iris-agent-core/agent/verification_evidence.py#L551) — classify_verification_command (L551–572)
  - [vendor/iris-agent-core/agent/verification_evidence.py:598](../../../vendor/iris-agent-core/agent/verification_evidence.py#L598) — record_terminal_result (L598–626)
  - [vendor/iris-agent-core/agent/verification_evidence.py:763](../../../vendor/iris-agent-core/agent/verification_evidence.py#L763) — verification_status (L763–805)
- 활성: **조건부**; 경로 **E15**.
- 호출 경로·게이트: terminal tool result → evidence → stop verify
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 검증 ledger
- 오분류/손실 가능성: 테스트명 매칭만으로 모든 user목표 완료 선언하면 과도
- 제거/유지 근거와 대체 인터페이스: 객관적인 command evidence로 유지, task success를 선언하지 않음

판단 조건:

- R67-C01: 실제 command canonical recipe
- R67-C02: exitcode/시점/changedfiles
- R67-C03: ad hoc 검증 경로

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

### R68 — Semantic Decision / P1

- 위치·함수:
  - [vendor/iris-agent-core/gateway/run_goals.py:301](../../../vendor/iris-agent-core/gateway/run_goals.py#L301) — GatewayGoalsMixin._post_turn_goal_continuation (L301–355)
- 활성: **조건부(Core Gateway)**; 경로 **E24**.
- 호출 경로·게이트: Core Gateway post_turn_hooks:380 → evaluate_after_turn → aux judge
- 모델 우회: 의미판단을 Host 코드/고정지침이 대신하거나 제한한다. 반드시 모델 추론 전체를 생략한다는 뜻은 아니다.
- 실제 부작용/영향: 추가판단모델+자동turn enqueue; IRIS native gateway 별도경로
- 오분류/손실 가능성: 제품 core API와 upstream gateway를 동일시; 불필요 보조추론
- 제거/유지 근거와 대체 인터페이스: IRIS 경로에 도입하지 않음; 지원하려면 주모델 goal/todo 상태로 통합

판단 조건:

- R68-C01: 명시 /goal active
- R68-C02: 보조 judge_goal 결과 should_continue
- R68-C03: 실제background/delegation 상태

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [vendor/iris-agent-core/iris_agent_cli/goals.py](../../../vendor/iris-agent-core/iris_agent_cli/goals.py)

### R69 — Deterministic Validation / KEEP

- 위치·함수:
  - [vendor/iris-agent-core/agent/voice_turn_route.py:134](../../../vendor/iris-agent-core/agent/voice_turn_route.py#L134) — begin_voice_turn_route (L134–172)
- 활성: **조건부(Core CLI/Gateway)**; 경로 **E24**.
- 호출 경로·게이트: Core turn setup → voice route → restore
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: provider 선택, 의미분류 없음
- 오분류/손실 가능성: NL intent classifier로 잘못 제거
- 제거/유지 근거와 대체 인터페이스: 사용자 설정 route는 유지; IRIS sidecar와 적용범위 구분

판단 조건:

- R69-C01: 명시 voice metadata/config
- R69-C02: 컨텍스트 capacity 맞아야 모델 route 교체

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

### R70 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/system/project_ops.py:260](../../../iris/system/project_ops.py#L260) — resolve_under_root (L260–274)
  - [iris/system/project_ops.py:465](../../../iris/system/project_ops.py#L465) — dangerous_delete_reason (L465–504)
  - [iris/system/project_ops.py:507](../../../iris/system/project_ops.py#L507) — resolve_delete_target (L507–556)
  - [iris/system/project_ops.py:1113](../../../iris/system/project_ops.py#L1113) — plan_run (L1113–1127)
  - [iris/system/project_ops.py:1130](../../../iris/system/project_ops.py#L1130) — build_run_command (L1130–1170)
- 활성: **활성**; 경로 **E18**.
- 호출 경로·게이트: 모델 project.write/delete/run → project_ops
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 명시 요청의 파일/프로세스 실행 안전검사
- 오분류/손실 가능성: 명령어/확장자 매핑까지 의미분류로 삭제하면 실행손실
- 제거/유지 근거와 대체 인터페이스: 경로/권한/실행환경 검증 유지; 주어진 tool args만 실행

판단 조건:

- R70-C01: root containment
- R70-C02: 위험삭제 system/home/repo 보호
- R70-C03: 명시 command/file 형식
- R70-C04: 파일확장자별 interpreter와 venv

관련 테스트(정적 참조, 미실행): [iris/system/_check_build_run_shell.py:16](../../../iris/system/_check_build_run_shell.py#L16), [iris/system/_check_build_run_shell.py:29](../../../iris/system/_check_build_run_shell.py#L29), [iris/system/_check_build_run_shell.py:34](../../../iris/system/_check_build_run_shell.py#L34), [iris/system/_check_build_run_shell.py:43](../../../iris/system/_check_build_run_shell.py#L43), [iris/system/_check_execution_policy.py:105](../../../iris/system/_check_execution_policy.py#L105), [iris/system/_check_execution_policy.py:110](../../../iris/system/_check_execution_policy.py#L110), [iris/system/_check_project_delete.py:38](../../../iris/system/_check_project_delete.py#L38), [iris/system/_check_project_delete.py:39](../../../iris/system/_check_project_delete.py#L39), [iris/system/_check_workspace_environment.py:123](../../../iris/system/_check_workspace_environment.py#L123), [iris/system/_check_workspace_environment.py:126](../../../iris/system/_check_workspace_environment.py#L126) (나머지는 호출 명세)

주변 회귀 후보: [iris/system/_check_execution_runtime.py](../../../iris/system/_check_execution_runtime.py), [iris/system/project_ops.py](../../../iris/system/project_ops.py)

### R71 — Technical Parsing / KEEP

- 위치·함수:
  - [iris/runtime/chat_context.py:53](../../../iris/runtime/chat_context.py#L53) — task_state (L53–67)
  - [iris/runtime/chat_context.py:120](../../../iris/runtime/chat_context.py#L120) — _summary (L120–148)
  - [iris/runtime/chat_context.py:186](../../../iris/runtime/chat_context.py#L186) — compact (L186–243)
- 활성: **활성**; 경로 **E02**.
- 호출 경로·게이트: main_window._compact_chat_context → chat_context → artifact refs
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: 컨텍스트/DB summary 저장; task선택 아님
- 오분류/손실 가능성: 문장 의미분류 제거를 context budget 제거로 확대하면 손실
- 제거/유지 근거와 대체 인터페이스: KV/FA 설정·token budget·원문참조/attachment coverage 유지

판단 조건:

- R71-C01: 활성 todo/run만 task_state
- R71-C02: 긴 코드/log를 hash+원본참조로 축약
- R71-C03: 예산초과 시 bounded compact

관련 테스트(정적 참조, 미실행): [tests/test_context_optimization.py:126](../../../tests/test_context_optimization.py#L126), [tests/test_context_optimization.py:28](../../../tests/test_context_optimization.py#L28), [tests/test_context_optimization.py:69](../../../tests/test_context_optimization.py#L69), [tests/test_execution_management_v2.py:208](../../../tests/test_execution_management_v2.py#L208), [tests/test_wave18_hotfix3_phase02.py:103](../../../tests/test_wave18_hotfix3_phase02.py#L103), [tests/test_wave18_hotfix3_phase02.py:117](../../../tests/test_wave18_hotfix3_phase02.py#L117), [tests/test_wave18_hotfix3_phase02.py:48](../../../tests/test_wave18_hotfix3_phase02.py#L48), [tests/test_wave18_hotfix3_phase02.py:53](../../../tests/test_wave18_hotfix3_phase02.py#L53), [tests/test_wave18_hotfix3_phase02.py:82](../../../tests/test_wave18_hotfix3_phase02.py#L82), [tests/test_wave18_hotfix3_phase03.py:203](../../../tests/test_wave18_hotfix3_phase03.py#L203) (나머지는 호출 명세)

주변 회귀 후보: [tests/test_wave19_hotfix_phase01.py](../../../tests/test_wave19_hotfix_phase01.py), [tests/test_past_chats.py](../../../tests/test_past_chats.py)

### R72 — Deterministic Validation / KEEP

- 위치·함수:
  - [iris/system/native_gateway.py:86](../../../iris/system/native_gateway.py#L86) — NativeGateway.authorize (L86–98)
  - [iris/system/native_gateway.py:224](../../../iris/system/native_gateway.py#L224) — NativeGateway.approval (L224–240)
  - [iris/system/native_gateway.py:389](../../../iris/system/native_gateway.py#L389) — NativeGateway._execute (L389–441)
- 활성: **활성**; 경로 **E20**.
- 호출 경로·게이트: control surface API → NativeGateway._execute → engine.runtime
- 모델 우회: 아니오 — 명시적 요청/결과의 기술 처리 또는 검증. 관련 항목의 의미 분기는 따로 이관한다.
- 실제 부작용/영향: gateway run·MCP 실행; GUI natural intercept 미경유
- 오분류/손실 가능성: upstream gateway의 goal judge와 같은경로로 오인
- 제거/유지 근거와 대체 인터페이스: native gateway와 GUI 동일 host validation; 기존 auth/approval UI 유지

판단 조건:

- R72-C01: token/principal/scope
- R72-C02: pending request_id approval
- R72-C03: run cancellation/context

관련 테스트(정적 참조, 미실행): 정확한 직접 호출로 연결된 테스트 없음. 상위 통합/동적 테스트 여부와 별개이며 새 계약 회귀가 필요하다.

주변 회귀 후보: [tests/test_gateway_execution_history.py](../../../tests/test_gateway_execution_history.py), [tests/test_wave18_mcp_gateway_extension.py](../../../tests/test_wave18_mcp_gateway_extension.py)


## 9. 함수 및 판단식 명세

선정 함수의 중복 제거 목록이다. 동일한 행에 여러 판단식이 있으면 조건행은 중복될 수 있다. 세부 의미는 C 조건 및 원문과 함께 읽는다.

| 함수 위치 | qualified name | 판단식 / leaf | 조건행 |
|---|---|---:|---|
| [iris/benchmark/agent_worker.py:11](../../../iris/benchmark/agent_worker.py#L11) | main | 0 / 0 | 없음 |
| [iris/engine/_sidecar_main.py:1327](../../../iris/engine/_sidecar_main.py#L1327) | _run_agent_turn | 35 / 43 | 1333, 1341, 1345, 1414, 1418, 1431, 1439, 1442, 1445, 1448, 1450, 1455, 1550, 1596, 1597, 1599, 1604, 1607, 1609, 1611, 1616, 1619, 1622, 1628, 1633, 1633, 1634, 1638, 1641, 1643, 1645, 1647, 1649, 1653, 1655 |
| [iris/engine/diagram_tool_nudge.py:55](../../../iris/engine/diagram_tool_nudge.py#L55) | looks_like_html_diagram_misuse | 4 / 7 | 57, 60, 64, 66 |
| [iris/engine/diagram_tool_nudge.py:83](../../../iris/engine/diagram_tool_nudge.py#L83) | DiagramToolNudge.observe | 3 / 3 | 84, 86, 90 |
| [iris/engine/diagram_tool_nudge.py:97](../../../iris/engine/diagram_tool_nudge.py#L97) | append_hint_to_last_tool_result | 6 / 6 | 100, 103, 106, 108, 111, 113 |
| [iris/engine/runtime.py:114](../../../iris/engine/runtime.py#L114) | _explicit_completion_requirement | 10 / 19 | 120, 127, 129, 133, 135, 137, 138, 141, 151, 156 |
| [iris/engine/runtime.py:161](../../../iris/engine/runtime.py#L161) | _missing_completion_evidence | 34 / 70 | 162, 165, 166, 168, 169, 172, 174, 178, 179, 183, 185, 187, 190, 193, 195, 197, 199, 200, 204, 207, 208, 210, 214, 216, 219, 221, 223, 227, 230, 233, 236, 239, 242, 244 |
| [iris/engine/runtime.py:248](../../../iris/engine/runtime.py#L248) | _restore_grounded_hyphens | 5 / 8 | 250, 253, 256, 258, 259 |
| [iris/engine/runtime.py:806](../../../iris/engine/runtime.py#L806) | Engine._reply_to_tool_request | 61 / 124 | 835, 840, 846, 848, 850, 852, 854, 856, 858, 860, 862, 867, 876, 881, 883, 889, 891, 893, 895, 899, 903, 905, 914, 919, 921, 923, 929, 935, 936, 937, 938, 940, 943, 953, 955, 956, 960, 960, 965, 966, 969, 975, 976, 977, 983, 992, 994, 1004, 1009, 1011, 1014, 1023, 1033, 1038, 1040, 1043, 1053, 1059, 1061, 1062, 1075 |
| [iris/engine/runtime.py:1106](../../../iris/engine/runtime.py#L1106) | Engine._read_turn_events | 40 / 53 | 1125, 1142, 1147, 1149, 1153, 1154, 1160, 1163, 1165, 1175, 1181, 1185, 1188, 1190, 1196, 1202, 1205, 1212, 1215, 1217, 1220, 1224, 1227, 1231, 1233, 1235, 1264, 1267, 1268, 1270, 1276, 1279, 1281, 1284, 1289, 1291, 1296, 1301, 1304, 1310 |
| [iris/engine/shell_assist_nudge.py:68](../../../iris/engine/shell_assist_nudge.py#L68) | result_is_shell_success | 7 / 7 | 70, 72, 74, 77, 79, 81, 83 |
| [iris/engine/shell_assist_nudge.py:89](../../../iris/engine/shell_assist_nudge.py#L89) | looks_like_shell_assist_target | 4 / 4 | 91, 93, 97, 100 |
| [iris/engine/shell_assist_nudge.py:113](../../../iris/engine/shell_assist_nudge.py#L113) | ShellAssistNudge.observe | 2 / 2 | 115, 117 |
| [iris/engine/tool_error_budget.py:49](../../../iris/engine/tool_error_budget.py#L49) | ToolErrorBudget.observe | 4 / 4 | 50, 53, 58, 63 |
| [iris/engine/tool_surface.py:128](../../../iris/engine/tool_surface.py#L128) | selection_request | 3 / 5 | 130, 132, 135 |
| [iris/engine/tool_surface.py:140](../../../iris/engine/tool_surface.py#L140) | assemble_iris_model_tools | 32 / 57 | 152, 163, 165, 167, 169, 171, 173, 175, 177, 180, 183, 186, 189, 193, 194, 195, 197, 199, 204, 206, 208, 210, 226, 228, 230, 231, 235, 241, 247, 248, 251, 252 |
| [iris/engine/tool_surface.py:266](../../../iris/engine/tool_surface.py#L266) | _string_list | 5 / 6 | 268, 269, 274, 276, 278 |
| [iris/engine/tool_surface.py:283](../../../iris/engine/tool_surface.py#L283) | _search_deferred | 7 / 8 | 284, 288, 291, 291, 292, 293, 294 |
| [iris/engine/tool_surface.py:300](../../../iris/engine/tool_surface.py#L300) | dispatch_iris_bridge | 13 / 14 | 311, 313, 316, 324, 326, 330, 335, 360, 362, 367, 374, 379, 385 |
| [iris/knowledge/answer_grounding.py:36](../../../iris/knowledge/answer_grounding.py#L36) | classify_turn | 4 / 7 | 38, 40, 42, 44 |
| [iris/knowledge/answer_grounding.py:49](../../../iris/knowledge/answer_grounding.py#L49) | turn_has_grounding_material | 2 / 2 | 51, 53 |
| [iris/knowledge/answer_grounding.py:58](../../../iris/knowledge/answer_grounding.py#L58) | wants_wiki_lookup | 1 / 1 | 60 |
| [iris/knowledge/answer_grounding.py:65](../../../iris/knowledge/answer_grounding.py#L65) | wants_iris_structure | 3 / 5 | 68, 70, 72 |
| [iris/knowledge/answer_grounding.py:98](../../../iris/knowledge/answer_grounding.py#L98) | today_search | 3 / 3 | 102, 104, 106 |
| [iris/knowledge/answer_grounding.py:114](../../../iris/knowledge/answer_grounding.py#L114) | material_from_history | 3 / 4 | 117, 120, 125 |
| [iris/knowledge/answer_grounding.py:130](../../../iris/knowledge/answer_grounding.py#L130) | settle_grounded_answer | 0 / 0 | 없음 |
| [iris/knowledge/material_excerpt.py:37](../../../iris/knowledge/material_excerpt.py#L37) | _classify | 7 / 8 | 39, 41, 47, 50, 55, 59, 61 |
| [iris/knowledge/material_excerpt.py:66](../../../iris/knowledge/material_excerpt.py#L66) | _resolve_raw | 4 / 5 | 67, 72, 77, 81 |
| [iris/knowledge/material_excerpt.py:86](../../../iris/knowledge/material_excerpt.py#L86) | collect_sources | 5 / 6 | 107, 114, 118, 120, 133 |
| [iris/knowledge/material_excerpt.py:140](../../../iris/knowledge/material_excerpt.py#L140) | turn_should_read_materials | 1 / 1 | 147 |
| [iris/knowledge/material_excerpt.py:177](../../../iris/knowledge/material_excerpt.py#L177) | _section_folder | 3 / 4 | 185, 189, 194 |
| [iris/knowledge/material_excerpt.py:205](../../../iris/knowledge/material_excerpt.py#L205) | _one_section | 5 / 5 | 207, 212, 215, 220, 222 |
| [iris/knowledge/material_excerpt.py:230](../../../iris/knowledge/material_excerpt.py#L230) | build_material_block | 3 / 3 | 239, 247, 250 |
| [iris/knowledge/pdf_export.py:45](../../../iris/knowledge/pdf_export.py#L45) | is_pdf_save_intent | 2 / 2 | 48, 51 |
| [iris/knowledge/pdf_export.py:56](../../../iris/knowledge/pdf_export.py#L56) | output_path_for | 2 / 2 | 60, 64 |
| [iris/knowledge/pdf_export.py:126](../../../iris/knowledge/pdf_export.py#L126) | verify_pdf_file | 2 / 3 | 131, 137 |
| [iris/knowledge/pdf_export.py:151](../../../iris/knowledge/pdf_export.py#L151) | save_pdf | 14 / 15 | 162, 172, 177, 195, 212, 213, 216, 224, 227, 229, 231, 233, 241, 248 |
| [iris/knowledge/wiki_claim.py:6](../../../iris/knowledge/wiki_claim.py#L6) | relocate_goal | 1 / 2 | 11 |
| [iris/knowledge/wiki_claim.py:16](../../../iris/knowledge/wiki_claim.py#L16) | wiki_work_goal | 2 / 2 | 17, 21 |
| [iris/knowledge/wiki_claim.py:28](../../../iris/knowledge/wiki_claim.py#L28) | settle_wiki_claim | 0 / 0 | 없음 |
| [iris/knowledge/wiki_classify.py:73](../../../iris/knowledge/wiki_classify.py#L73) | _best | 3 / 4 | 76, 77, 79 |
| [iris/knowledge/wiki_classify.py:162](../../../iris/knowledge/wiki_classify.py#L162) | _from_model | 5 / 6 | 174, 176, 177, 180, 182 |
| [iris/knowledge/wiki_classify.py:187](../../../iris/knowledge/wiki_classify.py#L187) | classify_note | 11 / 11 | 198, 204, 207, 212, 214, 218, 223, 226, 228, 231, 240 |
| [iris/knowledge/wiki_command.py:52](../../../iris/knowledge/wiki_command.py#L52) | _wants_summary | 0 / 0 | 없음 |
| [iris/knowledge/wiki_command.py:56](../../../iris/knowledge/wiki_command.py#L56) | _wants_translate | 0 / 0 | 없음 |
| [iris/knowledge/wiki_command.py:60](../../../iris/knowledge/wiki_command.py#L60) | _wants_replace_only | 0 / 0 | 없음 |
| [iris/knowledge/wiki_command.py:67](../../../iris/knowledge/wiki_command.py#L67) | _wants_keep | 1 / 1 | 68 |
| [iris/knowledge/wiki_command.py:73](../../../iris/knowledge/wiki_command.py#L73) | _wants_delete | 1 / 1 | 74 |
| [iris/knowledge/wiki_command.py:85](../../../iris/knowledge/wiki_command.py#L85) | _wants_list | 1 / 3 | 86 |
| [iris/knowledge/wiki_command.py:91](../../../iris/knowledge/wiki_command.py#L91) | _wants_open_note | 3 / 3 | 92, 94, 96 |
| [iris/knowledge/wiki_command.py:101](../../../iris/knowledge/wiki_command.py#L101) | _wants_create | 1 / 1 | 102 |
| [iris/knowledge/wiki_command.py:170](../../../iris/knowledge/wiki_command.py#L170) | parse_wiki_command | 12 / 20 | 178, 182, 184, 187, 190, 193, 197, 207, 211, 218, 220, 231 |
| [iris/knowledge/wiki_filing.py:38](../../../iris/knowledge/wiki_filing.py#L38) | _explicit_rel | 3 / 5 | 41, 43, 45 |
| [iris/knowledge/wiki_filing.py:50](../../../iris/knowledge/wiki_filing.py#L50) | file_user_note | 6 / 6 | 66, 71, 72, 73, 74, 92 |
| [iris/knowledge/wiki_filing.py:106](../../../iris/knowledge/wiki_filing.py#L106) | open_classifier | 1 / 1 | 120 |
| [iris/knowledge/wiki_filing.py:134](../../../iris/knowledge/wiki_filing.py#L134) | filing_kwargs | 0 / 0 | 없음 |
| [iris/knowledge/wiki_save_intent.py:59](../../../iris/knowledge/wiki_save_intent.py#L59) | is_wiki_save_intent | 3 / 7 | 63, 64, 66 |
| [iris/knowledge/wiki_save_intent.py:71](../../../iris/knowledge/wiki_save_intent.py#L71) | wants_summarize | 0 / 0 | 없음 |
| [iris/knowledge/wiki_save_intent.py:125](../../../iris/knowledge/wiki_save_intent.py#L125) | parse_wiki_save_request | 7 / 9 | 130, 133, 144, 146, 149, 157, 159 |
| [iris/knowledge/wiki_save_intent.py:173](../../../iris/knowledge/wiki_save_intent.py#L173) | keep_wiki_batch | 1 / 1 | 176 |
| [iris/knowledge/wiki_save_intent.py:181](../../../iris/knowledge/wiki_save_intent.py#L181) | followup_wiki_save | 2 / 3 | 189, 192 |
| [iris/knowledge/wiki_save_intent.py:203](../../../iris/knowledge/wiki_save_intent.py#L203) | reject_attachment_rewrite | 2 / 2 | 208, 210 |
| [iris/learning/skill_router.py:52](../../../iris/learning/skill_router.py#L52) | _app_bonus | 2 / 3 | 57, 59 |
| [iris/learning/skill_router.py:64](../../../iris/learning/skill_router.py#L64) | extract_values | 4 / 4 | 67, 70, 75, 78 |
| [iris/learning/skill_router.py:83](../../../iris/learning/skill_router.py#L83) | match_skill | 5 / 9 | 85, 87, 96, 99, 104 |
| [iris/mcp/native_manager.py:189](../../../iris/mcp/native_manager.py#L189) | NativeMCPManager.invoke_binding | 14 / 18 | 200, 203, 206, 208, 215, 217, 219, 229, 230, 231, 234, 242, 249, 252 |
| [iris/mcp/native_manager.py:492](../../../iris/mcp/native_manager.py#L492) | _validate_arguments | 2 / 2 | 498, 504 |
| [iris/mcp/native_manager.py:511](../../../iris/mcp/native_manager.py#L511) | _operate | 19 / 22 | 519, 522, 523, 526, 549, 554, 556, 558, 559, 562, 563, 567, 570, 572, 575, 577, 583, 585, 593 |
| [iris/runtime/agent_local_gate.py:6](../../../iris/runtime/agent_local_gate.py#L6) | iris_agent_owns_local_intents | 0 / 0 | 없음 |
| [iris/runtime/attachment_context.py:235](../../../iris/runtime/attachment_context.py#L235) | query_terms | 1 / 1 | 243 |
| [iris/runtime/attachment_context.py:285](../../../iris/runtime/attachment_context.py#L285) | _relevant_chunks | 2 / 2 | 294, 298 |
| [iris/runtime/chat_context.py:53](../../../iris/runtime/chat_context.py#L53) | task_state | 3 / 6 | 57, 60, 62 |
| [iris/runtime/chat_context.py:120](../../../iris/runtime/chat_context.py#L120) | _summary | 4 / 5 | 125, 138, 140, 146 |
| [iris/runtime/chat_context.py:186](../../../iris/runtime/chat_context.py#L186) | compact | 14 / 22 | 189, 191, 199, 201, 206, 208, 209, 213, 219, 222, 225, 229, 231, 233 |
| [iris/runtime/todo_evidence_ledger.py:34](../../../iris/runtime/todo_evidence_ledger.py#L34) | HostEvidenceLedger.mint | 2 / 2 | 37, 41 |
| [iris/runtime/todo_evidence_ledger.py:57](../../../iris/runtime/todo_evidence_ledger.py#L57) | HostEvidenceLedger.verify | 6 / 8 | 59, 64, 68, 70, 74, 76 |
| [iris/runtime/todo_evidence_ledger.py:80](../../../iris/runtime/todo_evidence_ledger.py#L80) | HostEvidenceLedger.consume | 0 / 0 | 없음 |
| [iris/runtime/todo_evidence_ledger.py:85](../../../iris/runtime/todo_evidence_ledger.py#L85) | HostEvidenceLedger._checked | 4 / 6 | 87, 89, 91, 93 |
| [iris/runtime/tool_force.py:40](../../../iris/runtime/tool_force.py#L40) | tool_activity | 4 / 5 | 43, 46, 50, 53 |
| [iris/runtime/tool_force.py:59](../../../iris/runtime/tool_force.py#L59) | is_exit_tool_name | 0 / 0 | 없음 |
| [iris/runtime/tool_force.py:63](../../../iris/runtime/tool_force.py#L63) | side_effect_goal | 1 / 1 | 65 |
| [iris/runtime/tool_force.py:70](../../../iris/runtime/tool_force.py#L70) | unwrap_respond_payload | 10 / 12 | 72, 74, 76, 78, 78, 80, 85, 87, 89, 89 |
| [iris/runtime/tool_force.py:94](../../../iris/runtime/tool_force.py#L94) | exit_tool_only | 0 / 0 | 없음 |
| [iris/runtime/tool_force.py:99](../../../iris/runtime/tool_force.py#L99) | honesty_rejects_side_effect_success | 3 / 3 | 107, 109, 111 |
| [iris/runtime/turn_followthrough.py:65](../../../iris/runtime/turn_followthrough.py#L65) | counts_as_tool_ok | 5 / 8 | 69, 72, 74, 78, 79 |
| [iris/runtime/turn_followthrough.py:84](../../../iris/runtime/turn_followthrough.py#L84) | decide_followthrough | 7 / 16 | 96, 99, 101, 104, 106, 109, 111 |
| [iris/runtime/turn_followthrough.py:118](../../../iris/runtime/turn_followthrough.py#L118) | _asks_choice | 1 / 1 | 119 |
| [iris/runtime/turn_followthrough.py:124](../../../iris/runtime/turn_followthrough.py#L124) | _promises_more | 0 / 0 | 없음 |
| [iris/runtime/turn_followthrough.py:134](../../../iris/runtime/turn_followthrough.py#L134) | _wiki_save_goal | 0 / 0 | 없음 |
| [iris/runtime/turn_followthrough.py:140](../../../iris/runtime/turn_followthrough.py#L140) | _relocate_goal | 0 / 0 | 없음 |
| [iris/runtime/turn_followthrough.py:146](../../../iris/runtime/turn_followthrough.py#L146) | _claims_done | 0 / 0 | 없음 |
| [iris/runtime/turn_verify.py:50](../../../iris/runtime/turn_verify.py#L50) | verify_file_create_turn | 8 / 11 | 70, 72, 75, 105, 108, 114, 117, 120 |
| [iris/runtime/user_turn_dispatcher.py:61](../../../iris/runtime/user_turn_dispatcher.py#L61) | UserTurnDispatcher.submit | 5 / 7 | 71, 72, 75, 79, 83 |
| [iris/runtime/user_turn_dispatcher.py:90](../../../iris/runtime/user_turn_dispatcher.py#L90) | UserTurnDispatcher.finish_active_turn | 4 / 4 | 93, 95, 98, 100 |
| [iris/runtime/user_turn_dispatcher.py:129](../../../iris/runtime/user_turn_dispatcher.py#L129) | UserTurnDispatcher._enqueue | 4 / 5 | 131, 134, 138, 140 |
| [iris/runtime/user_turn_dispatcher.py:143](../../../iris/runtime/user_turn_dispatcher.py#L143) | UserTurnDispatcher._promote | 2 / 5 | 145, 147 |
| [iris/runtime/voice_intents.py:234](../../../iris/runtime/voice_intents.py#L234) | normalize | 1 / 1 | 237 |
| [iris/runtime/voice_intents.py:292](../../../iris/runtime/voice_intents.py#L292) | allowed_intents | 1 / 2 | 297 |
| [iris/runtime/voice_intents.py:302](../../../iris/runtime/voice_intents.py#L302) | prompts_for | 1 / 1 | 307 |
| [iris/runtime/voice_intents.py:311](../../../iris/runtime/voice_intents.py#L311) | _match_spec | 9 / 12 | 312, 316, 323, 329, 335, 339, 342, 345, 347 |
| [iris/runtime/voice_intents.py:353](../../../iris/runtime/voice_intents.py#L353) | match_intent | 4 / 5 | 364, 370, 373, 375 |
| [iris/storage/execution_history.py:174](../../../iris/storage/execution_history.py#L174) | ExecutionHistory.event | 2 / 2 | 175, 183 |
| [iris/storage/execution_history.py:204](../../../iris/storage/execution_history.py#L204) | ExecutionHistory.finish | 2 / 3 | 205, 207 |
| [iris/storage/execution_history.py:211](../../../iris/storage/execution_history.py#L211) | ExecutionHistory.finish.finish | 1 / 1 | 212 |
| [iris/system/control_surface.py:342](../../../iris/system/control_surface.py#L342) | ActionRegistry.invoke | 16 / 19 | 345, 348, 350, 354, 361, 364, 372, 373, 374, 375, 380, 387, 390, 391, 394, 395 |
| [iris/system/github_extension_install.py:114](../../../iris/system/github_extension_install.py#L114) | parse_extension_request | 5 / 17 | 117, 127, 129, 131, 133 |
| [iris/system/github_extension_install.py:140](../../../iris/system/github_extension_install.py#L140) | parse_secret_reply | 6 / 11 | 141, 142, 146, 148, 150, 154 |
| [iris/system/github_extension_install.py:165](../../../iris/system/github_extension_install.py#L165) | parse_dir_reply | 3 / 5 | 168, 171, 177 |
| [iris/system/github_extension_install.py:1018](../../../iris/system/github_extension_install.py#L1018) | _mcp_specs | 14 / 16 | 1019, 1020, 1021, 1028, 1030, 1032, 1035, 1037, 1041, 1043, 1045, 1048, 1050, 1052 |
| [iris/system/github_extension_install.py:1144](../../../iris/system/github_extension_install.py#L1144) | _spec_from_readme | 7 / 11 | 1150, 1152, 1156, 1158, 1161, 1166, 1170 |
| [iris/system/github_extension_install.py:1176](../../../iris/system/github_extension_install.py#L1176) | _readme_requires_dir | 1 / 1 | 1178 |
| [iris/system/github_extension_install.py:1186](../../../iris/system/github_extension_install.py#L1186) | _spec_from_block | 7 / 7 | 1188, 1191, 1193, 1197, 1199, 1200, 1206 |
| [iris/system/iris_agent_memory_nudge.py:110](../../../iris/system/iris_agent_memory_nudge.py#L110) | _nudge_block | 1 / 1 | 111 |
| [iris/system/iris_agent_memory_nudge.py:145](../../../iris/system/iris_agent_memory_nudge.py#L145) | ensure_memory_nudge | 5 / 67 | 146, 150, 153, 219, 220 |
| [iris/system/iris_agent_tool_choice.py:199](../../../iris/system/iris_agent_tool_choice.py#L199) | apply_iris_agent_tool_choice_overlay | 1 / 1 | 204 |
| [iris/system/iris_agent_tool_choice.py:306](../../../iris/system/iris_agent_tool_choice.py#L306) | iris_tool_force_policy | 2 / 2 | 311, 313 |
| [iris/system/native_gateway.py:86](../../../iris/system/native_gateway.py#L86) | NativeGateway.authorize | 5 / 8 | 87, 89, 92, 95, 98 |
| [iris/system/native_gateway.py:224](../../../iris/system/native_gateway.py#L224) | NativeGateway.approval | 5 / 11 | 227, 228, 231, 235, 238 |
| [iris/system/native_gateway.py:389](../../../iris/system/native_gateway.py#L389) | NativeGateway._execute | 13 / 14 | 393, 405, 407, 410, 412, 414, 416, 418, 425, 429, 430, 433, 435 |
| [iris/system/project_ops.py:75](../../../iris/system/project_ops.py#L75) | find_similar_projects | 10 / 19 | 84, 94, 100, 105, 108, 111, 115, 117, 130, 141 |
| [iris/system/project_ops.py:146](../../../iris/system/project_ops.py#L146) | pick_similar_project | 4 / 5 | 160, 162, 165, 167 |
| [iris/system/project_ops.py:260](../../../iris/system/project_ops.py#L260) | resolve_under_root | 3 / 4 | 265, 269, 272 |
| [iris/system/project_ops.py:330](../../../iris/system/project_ops.py#L330) | is_run_request | 0 / 0 | 없음 |
| [iris/system/project_ops.py:446](../../../iris/system/project_ops.py#L446) | default_generated_rel_path | 0 / 0 | 없음 |
| [iris/system/project_ops.py:465](../../../iris/system/project_ops.py#L465) | dangerous_delete_reason | 9 / 14 | 471, 474, 476, 479, 486, 488, 491, 493, 502 |
| [iris/system/project_ops.py:507](../../../iris/system/project_ops.py#L507) | resolve_delete_target | 11 / 12 | 519, 520, 523, 525, 527, 529, 531, 538, 542, 545, 554 |
| [iris/system/project_ops.py:1113](../../../iris/system/project_ops.py#L1113) | plan_run | 2 / 4 | 1120, 1122 |
| [iris/system/project_ops.py:1130](../../../iris/system/project_ops.py#L1130) | build_run_command | 10 / 12 | 1137, 1139, 1144, 1147, 1148, 1156, 1159, 1161, 1163, 1165 |
| [iris/ui/chat/file_write_claim.py:72](../../../iris/ui/chat/file_write_claim.py#L72) | contains_completion_claim | 0 / 0 | 없음 |
| [iris/ui/chat/file_write_claim.py:76](../../../iris/ui/chat/file_write_claim.py#L76) | turn_write_evidence | 3 / 4 | 82, 85, 87 |
| [iris/ui/chat/file_write_claim.py:92](../../../iris/ui/chat/file_write_claim.py#L92) | file_create_goal | 0 / 0 | 없음 |
| [iris/ui/chat/file_write_claim.py:96](../../../iris/ui/chat/file_write_claim.py#L96) | requires_file_execution | 1 / 1 | 98 |
| [iris/ui/chat/file_write_claim.py:105](../../../iris/ui/chat/file_write_claim.py#L105) | named_rel_paths | 2 / 3 | 110, 113 |
| [iris/ui/chat/file_write_claim.py:141](../../../iris/ui/chat/file_write_claim.py#L141) | plan_local_file_writes | 5 / 6 | 146, 150, 152, 154, 163 |
| [iris/ui/chat/file_write_claim.py:172](../../../iris/ui/chat/file_write_claim.py#L172) | verified_write_path | 5 / 7 | 174, 176, 177, 181, 184 |
| [iris/ui/chat/file_write_claim.py:199](../../../iris/ui/chat/file_write_claim.py#L199) | settle_completion_claim | 3 / 3 | 218, 220, 222 |
| [iris/ui/chat/file_write_claim.py:228](../../../iris/ui/chat/file_write_claim.py#L228) | image_write_request | 1 / 1 | 229 |
| [iris/ui/chat/file_write_claim.py:278](../../../iris/ui/chat/file_write_claim.py#L278) | prepare_image_code_pipe | 5 / 7 | 290, 301, 303, 305, 308 |
| [iris/ui/chat/file_write_claim.py:327](../../../iris/ui/chat/file_write_claim.py#L327) | commit_extracted_code | 2 / 3 | 334, 340 |
| [iris/ui/chat/file_write_claim.py:344](../../../iris/ui/chat/file_write_claim.py#L344) | apply_image_code_pipe | 2 / 2 | 373, 375 |
| [iris/ui/chat/name_plan.py:133](../../../iris/ui/chat/name_plan.py#L133) | infer_english_stem | 7 / 7 | 137, 141, 142, 149, 151, 154, 156 |
| [iris/ui/chat/name_plan.py:162](../../../iris/ui/chat/name_plan.py#L162) | resolve_create_rel_path | 4 / 4 | 176, 179, 181, 184 |
| [iris/ui/chat/no_toolcalls_gate.py:51](../../../iris/ui/chat/no_toolcalls_gate.py#L51) | tool_intent_utterance | 1 / 1 | 54 |
| [iris/ui/chat/no_toolcalls_gate.py:59](../../../iris/ui/chat/no_toolcalls_gate.py#L59) | turn_notice | 4 / 5 | 71, 73, 75, 77 |
| [iris/ui/wiki_turn.py:12](../../../iris/ui/wiki_turn.py#L12) | wiki_requests_go_to_hermes | 0 / 0 | 없음 |
| [iris/ui/wiki_turn.py:17](../../../iris/ui/wiki_turn.py#L17) | local_document_wiki_save_enabled | 0 / 0 | 없음 |
| [iris/ui/wiki_turn.py:22](../../../iris/ui/wiki_turn.py#L22) | try_wiki_command | 1 / 1 | 29 |
| [iris/ui/wiki_turn.py:181](../../../iris/ui/wiki_turn.py#L181) | _start | 3 / 4 | 182, 202, 211 |
| [iris/ui/window/main_window.py:277](../../../iris/ui/window/main_window.py#L277) | is_pinned_status_question | 2 / 2 | 285, 287 |
| [iris/ui/window/main_window.py:4526](../../../iris/ui/window/main_window.py#L4526) | MainWindow._start_wiki_import_async | 7 / 9 | 4529, 4532, 4541, 4546, 4546, 4555, 4556 |
| [iris/ui/window/main_window.py:4631](../../../iris/ui/window/main_window.py#L4631) | MainWindow._try_local_extension_install | 11 / 13 | 4640, 4645, 4646, 4650, 4651, 4657, 4659, 4668, 4670, 4680, 4683 |
| [iris/ui/window/main_window.py:4779](../../../iris/ui/window/main_window.py#L4779) | MainWindow._try_local_pinned_status | 3 / 3 | 4781, 4784, 4787 |
| [iris/ui/window/main_window.py:4800](../../../iris/ui/window/main_window.py#L4800) | MainWindow._try_local_skill_run | 5 / 6 | 4805, 4812, 4822, 4837, 4847 |
| [iris/ui/window/main_window.py:4881](../../../iris/ui/window/main_window.py#L4881) | MainWindow._try_local_wiki_save | 14 / 18 | 4886, 4895, 4897, 4901, 4911, 4929, 4929, 4930, 4931, 4936, 4940, 4966, 4973, 4977 |
| [iris/ui/window/main_window.py:4988](../../../iris/ui/window/main_window.py#L4988) | MainWindow._try_local_pdf_save | 6 / 9 | 4992, 4999, 5007, 5010, 5013, 5019 |
| [iris/ui/window/main_window.py:5511](../../../iris/ui/window/main_window.py#L5511) | MainWindow._with_past_chats | 3 / 7 | 5539, 5547, 5671 |
| [iris/ui/window/main_window.py:7342](../../../iris/ui/window/main_window.py#L7342) | MainWindow._should_dedupe_voice_text | 3 / 6 | 7344, 7347, 7350 |
| [iris/ui/window/main_window.py:7355](../../../iris/ui/window/main_window.py#L7355) | MainWindow._strip_wake_word | 2 / 2 | 7360, 7362 |
| [iris/ui/window/main_window.py:7367](../../../iris/ui/window/main_window.py#L7367) | MainWindow._is_self_echo_transcript | 4 / 6 | 7368, 7370, 7373, 7378 |
| [iris/ui/window/main_window.py:7410](../../../iris/ui/window/main_window.py#L7410) | MainWindow._is_voice_stop_intent | 0 / 0 | 없음 |
| [iris/ui/window/main_window.py:7421](../../../iris/ui/window/main_window.py#L7421) | MainWindow._submit_voice_turn | 14 / 18 | 7423, 7427, 7429, 7433, 7437, 7441, 7447, 7449, 7453, 7457, 7459, 7461, 7466, 7479 |
| [iris/ui/window/main_window.py:9312](../../../iris/ui/window/main_window.py#L9312) | MainWindow._try_local_ide_control | 4 / 4 | 9329, 9332, 9342, 9345 |
| [iris/ui/window/main_window.py:9356](../../../iris/ui/window/main_window.py#L9356) | MainWindow._try_local_workspace_control | 8 / 8 | 9370, 9385, 9389, 9425, 9432, 9434, 9436, 9438 |
| [iris/ui/window/main_window.py:9492](../../../iris/ui/window/main_window.py#L9492) | MainWindow._chat_messages_with_project_context | 22 / 30 | 9503, 9506, 9512, 9514, 9517, 9517, 9520, 9521, 9535, 9542, 9634, 9635, 9642, 9657, 9668, 9673, 9679, 9680, 9684, 9686, 9699, 9702 |
| [services/voice_runtime/tone_router.py:156](../../../services/voice_runtime/tone_router.py#L156) | classify_text_tone | 7 / 10 | 159, 162, 165, 168, 170, 173, 176 |
| [vendor/iris-agent-core/agent/agent_runtime_helpers.py:2591](../../../vendor/iris-agent-core/agent/agent_runtime_helpers.py#L2591) | repair_tool_call | 8 / 9 | 2596, 2609, 2611, 2621, 2624, 2631, 2635, 2638 |
| [vendor/iris-agent-core/agent/agent_runtime_helpers.py:3168](../../../vendor/iris-agent-core/agent/agent_runtime_helpers.py#L3168) | looks_like_codex_intermediate_ack | 13 / 18 | 3178, 3181, 3229, 3230, 3248, 3256, 3259, 3263, 3269, 3300, 3304, 3306, 3311 |
| [vendor/iris-agent-core/agent/agent_runtime_helpers.py:3341](../../../vendor/iris-agent-core/agent/agent_runtime_helpers.py#L3341) | looks_like_degenerate_final | 4 / 9 | 3348, 3350, 3352, 3355 |
| [vendor/iris-agent-core/agent/agent_runtime_helpers.py:3389](../../../vendor/iris-agent-core/agent/agent_runtime_helpers.py#L3389) | trailing_continue_intent | 1 / 2 | 3392 |
| [vendor/iris-agent-core/agent/agent_runtime_helpers.py:3423](../../../vendor/iris-agent-core/agent/agent_runtime_helpers.py#L3423) | promoted_reasoning_announces_action | 1 / 1 | 3430 |
| [vendor/iris-agent-core/agent/agent_runtime_helpers.py:3439](../../../vendor/iris-agent-core/agent/agent_runtime_helpers.py#L3439) | intent_ack_continuation_mode | 6 / 10 | 3444, 3446, 3448, 3450, 3450, 3452 |
| [vendor/iris-agent-core/agent/memory_provider.py:75](../../../vendor/iris-agent-core/agent/memory_provider.py#L75) | is_trivial_prompt | 1 / 2 | 79 |
| [vendor/iris-agent-core/agent/skill_preprocessing.py:47](../../../vendor/iris-agent-core/agent/skill_preprocessing.py#L47) | run_inline_shell | 5 / 7 | 51, 55, 62, 78, 82 |
| [vendor/iris-agent-core/agent/skill_preprocessing.py:89](../../../vendor/iris-agent-core/agent/skill_preprocessing.py#L89) | expand_inline_shell | 1 / 1 | 91 |
| [vendor/iris-agent-core/agent/skill_preprocessing.py:142](../../../vendor/iris-agent-core/agent/skill_preprocessing.py#L142) | preprocess_skill_content | 4 / 5 | 149, 151, 152, 154 |
| [vendor/iris-agent-core/agent/turn_final_response.py:71](../../../vendor/iris-agent-core/agent/turn_final_response.py#L71) | finish_text_response | 24 / 41 | 117, 130, 137, 145, 158, 160, 215, 217, 220, 231, 232, 238, 246, 255, 268, 279, 292, 300, 334, 348, 358, 362, 363, 383 |
| [vendor/iris-agent-core/agent/turn_stop_gates.py:36](../../../vendor/iris-agent-core/agent/turn_stop_gates.py#L36) | _verify_on_stop_nudge | 1 / 1 | 42 |
| [vendor/iris-agent-core/agent/turn_stop_gates.py:53](../../../vendor/iris-agent-core/agent/turn_stop_gates.py#L53) | _pre_verify_nudge | 2 / 4 | 62, 65 |
| [vendor/iris-agent-core/agent/turn_stop_gates.py:80](../../../vendor/iris-agent-core/agent/turn_stop_gates.py#L80) | _kanban_stop_nudge | 0 / 0 | 없음 |
| [vendor/iris-agent-core/agent/turn_stop_gates.py:98](../../../vendor/iris-agent-core/agent/turn_stop_gates.py#L98) | _late_lsp_verdicts | 2 / 3 | 103, 112 |
| [vendor/iris-agent-core/agent/verification_evidence.py:551](../../../vendor/iris-agent-core/agent/verification_evidence.py#L551) | classify_verification_command | 2 / 3 | 564, 567 |
| [vendor/iris-agent-core/agent/verification_evidence.py:598](../../../vendor/iris-agent-core/agent/verification_evidence.py#L598) | record_terminal_result | 5 / 7 | 608, 611, 618, 621, 624 |
| [vendor/iris-agent-core/agent/verification_evidence.py:763](../../../vendor/iris-agent-core/agent/verification_evidence.py#L763) | verification_status | 8 / 9 | 770, 773, 784, 787, 791, 793, 801, 805 |
| [vendor/iris-agent-core/agent/voice_turn_route.py:134](../../../vendor/iris-agent-core/agent/voice_turn_route.py#L134) | begin_voice_turn_route | 8 / 10 | 136, 144, 148, 153, 156, 157, 159, 170 |
| [vendor/iris-agent-core/gateway/run_goals.py:301](../../../vendor/iris-agent-core/gateway/run_goals.py#L301) | GatewayGoalsMixin._post_turn_goal_continuation | 5 / 10 | 312, 334, 337, 339, 352 |

## 10. 직접 호출 지점 명세

정적 연결 목록이며 callback/동적 주입/객체 별칭은 제외한다. Core conversation_loop.py:1751은 함수를 인자로 전달해 실행하고, turn_tool_validation.py:105는 동적 agent._repair_tool_call을 호출하며, gateway/run_goals.py:380은 hook으로 등록한다. 따라서 직접해석 호출 수 0인 항목을 dead라고 판정하지 않았다. 이러한 동적 경로는 E 원장에 별도로 추적했다.

### 제품 직접 호출

| 호출 위치 (column은 0-based) | 호출자 | 대상 |
|---|---|---|
| [iris/benchmark/agent_worker.py:64](../../../iris/benchmark/agent_worker.py#L64) c4 | <module> | iris/benchmark/agent_worker.py:main |
| [iris/engine/_sidecar_main.py:845](../../../iris/engine/_sidecar_main.py#L845) c23 | _instrument_ollama_context.build_with_budget | iris/ui/chat/file_write_claim.py:requires_file_execution |
| [iris/engine/_sidecar_main.py:1418](../../../iris/engine/_sidecar_main.py#L1418) c11 | _run_agent_turn | iris/ui/chat/file_write_claim.py:requires_file_execution |
| [iris/engine/_sidecar_main.py:1709](../../../iris/engine/_sidecar_main.py#L1709) c8 | _handle_turn | iris/engine/_sidecar_main.py:_run_agent_turn |
| [iris/engine/diagram_tool_nudge.py:86](../../../iris/engine/diagram_tool_nudge.py#L86) c15 | DiagramToolNudge.observe | iris/engine/diagram_tool_nudge.py:looks_like_html_diagram_misuse |
| [iris/engine/runtime.py:120](../../../iris/engine/runtime.py#L120) c7 | _explicit_completion_requirement | iris/ui/chat/file_write_claim.py:requires_file_execution |
| [iris/engine/runtime.py:1139](../../../iris/engine/runtime.py#L1139) c22 | Engine._read_turn_events | iris/engine/runtime.py:_explicit_completion_requirement |
| [iris/engine/runtime.py:1238](../../../iris/engine/runtime.py#L1238) c24 | Engine._read_turn_events | iris/engine/runtime.py:Engine._reply_to_tool_request |
| [iris/engine/runtime.py:1266](../../../iris/engine/runtime.py#L1266) c37 | Engine._read_turn_events | iris/engine/runtime.py:_restore_grounded_hyphens |
| [iris/engine/runtime.py:1270](../../../iris/engine/runtime.py#L1270) c34 | Engine._read_turn_events | iris/engine/runtime.py:_missing_completion_evidence |
| [iris/engine/runtime.py:1404](../../../iris/engine/runtime.py#L1404) c27 | Engine._run_turn | iris/engine/runtime.py:Engine._read_turn_events |
| [iris/engine/shell_assist_nudge.py:93](../../../iris/engine/shell_assist_nudge.py#L93) c11 | looks_like_shell_assist_target | iris/engine/shell_assist_nudge.py:result_is_shell_success |
| [iris/engine/shell_assist_nudge.py:117](../../../iris/engine/shell_assist_nudge.py#L117) c15 | ShellAssistNudge.observe | iris/engine/shell_assist_nudge.py:looks_like_shell_assist_target |
| [iris/engine/tool_surface.py:325](../../../iris/engine/tool_surface.py#L325) c23 | dispatch_iris_bridge | iris/engine/tool_surface.py:_string_list |
| [iris/engine/tool_surface.py:337](../../../iris/engine/tool_surface.py#L337) c22 | dispatch_iris_bridge | iris/engine/tool_surface.py:_search_deferred |
| [iris/engine/tool_surface.py:361](../../../iris/engine/tool_surface.py#L361) c21 | dispatch_iris_bridge | iris/engine/tool_surface.py:_string_list |
| [iris/infrastructure/agent_runtime.py:661](../../../iris/infrastructure/agent_runtime.py#L661) c20 | apply_iris_agent_baseline_overlays | iris/system/iris_agent_tool_choice.py:apply_iris_agent_tool_choice_overlay |
| [iris/knowledge/answer_grounding.py:55](../../../iris/knowledge/answer_grounding.py#L55) c16 | turn_has_grounding_material | iris/knowledge/answer_grounding.py:material_from_history |
| [iris/knowledge/material_excerpt.py:80](../../../iris/knowledge/material_excerpt.py#L80) c14 | _resolve_raw | iris/knowledge/material_excerpt.py:_classify |
| [iris/knowledge/material_excerpt.py:124](../../../iris/knowledge/material_excerpt.py#L124) c14 | collect_sources | iris/knowledge/material_excerpt.py:_resolve_raw |
| [iris/knowledge/material_excerpt.py:147](../../../iris/knowledge/material_excerpt.py#L147) c7 | turn_should_read_materials | iris/knowledge/pdf_export.py:is_pdf_save_intent |
| [iris/knowledge/material_excerpt.py:150](../../../iris/knowledge/material_excerpt.py#L150) c8 | turn_should_read_materials | iris/knowledge/material_excerpt.py:collect_sources |
| [iris/knowledge/material_excerpt.py:221](../../../iris/knowledge/material_excerpt.py#L221) c15 | _one_section | iris/knowledge/material_excerpt.py:_section_folder |
| [iris/knowledge/material_excerpt.py:239](../../../iris/knowledge/material_excerpt.py#L239) c7 | build_material_block | iris/knowledge/pdf_export.py:is_pdf_save_intent |
| [iris/knowledge/material_excerpt.py:241](../../../iris/knowledge/material_excerpt.py#L241) c11 | build_material_block | iris/knowledge/material_excerpt.py:collect_sources |
| [iris/knowledge/material_excerpt.py:249](../../../iris/knowledge/material_excerpt.py#L249) c13 | build_material_block | iris/knowledge/material_excerpt.py:_one_section |
| [iris/knowledge/pdf_export.py:230](../../../iris/knowledge/pdf_export.py#L230) c22 | save_pdf | iris/knowledge/pdf_export.py:verify_pdf_file |
| [iris/knowledge/pdf_export.py:247](../../../iris/knowledge/pdf_export.py#L247) c15 | save_pdf | iris/knowledge/pdf_export.py:verify_pdf_file |
| [iris/knowledge/wiki_claim.py:17](../../../iris/knowledge/wiki_claim.py#L17) c7 | wiki_work_goal | iris/knowledge/wiki_claim.py:relocate_goal |
| [iris/knowledge/wiki_classify.py:199](../../../iris/knowledge/wiki_classify.py#L199) c15 | classify_note | iris/knowledge/wiki_classify.py:_from_model |
| [iris/knowledge/wiki_classify.py:203](../../../iris/knowledge/wiki_classify.py#L203) c15 | classify_note | iris/knowledge/wiki_classify.py:_from_model |
| [iris/knowledge/wiki_classify.py:205](../../../iris/knowledge/wiki_classify.py#L205) c15 | classify_note | iris/knowledge/wiki_classify.py:_from_model |
| [iris/knowledge/wiki_classify.py:208](../../../iris/knowledge/wiki_classify.py#L208) c15 | classify_note | iris/knowledge/wiki_classify.py:_from_model |
| [iris/knowledge/wiki_classify.py:213](../../../iris/knowledge/wiki_classify.py#L213) c15 | classify_note | iris/knowledge/wiki_classify.py:_from_model |
| [iris/knowledge/wiki_classify.py:222](../../../iris/knowledge/wiki_classify.py#L222) c16 | classify_note | iris/knowledge/wiki_classify.py:_best |
| [iris/knowledge/wiki_classify.py:230](../../../iris/knowledge/wiki_classify.py#L230) c12 | classify_note | iris/knowledge/wiki_classify.py:_best |
| [iris/knowledge/wiki_command.py:68](../../../iris/knowledge/wiki_command.py#L68) c7 | _wants_keep | iris/knowledge/wiki_command.py:_wants_replace_only |
| [iris/knowledge/wiki_command.py:154](../../../iris/knowledge/wiki_command.py#L154) c15 | _about_note | iris/knowledge/wiki_command.py:_wants_keep |
| [iris/knowledge/wiki_command.py:154](../../../iris/knowledge/wiki_command.py#L154) c36 | _about_note | iris/knowledge/wiki_command.py:_wants_summary |
| [iris/knowledge/wiki_command.py:154](../../../iris/knowledge/wiki_command.py#L154) c60 | _about_note | iris/knowledge/wiki_command.py:_wants_translate |
| [iris/knowledge/wiki_command.py:155](../../../iris/knowledge/wiki_command.py#L155) c28 | _about_note | iris/knowledge/wiki_command.py:_wants_summary |
| [iris/knowledge/wiki_command.py:155](../../../iris/knowledge/wiki_command.py#L155) c52 | _about_note | iris/knowledge/wiki_command.py:_wants_translate |
| [iris/knowledge/wiki_command.py:155](../../../iris/knowledge/wiki_command.py#L155) c78 | _about_note | iris/knowledge/wiki_command.py:_wants_keep |
| [iris/knowledge/wiki_command.py:161](../../../iris/knowledge/wiki_command.py#L161) c16 | _save_flags | iris/knowledge/wiki_command.py:_wants_summary |
| [iris/knowledge/wiki_command.py:162](../../../iris/knowledge/wiki_command.py#L162) c16 | _save_flags | iris/knowledge/wiki_command.py:_wants_translate |
| [iris/knowledge/wiki_command.py:163](../../../iris/knowledge/wiki_command.py#L163) c14 | _save_flags | iris/knowledge/wiki_command.py:_wants_replace_only |
| [iris/knowledge/wiki_command.py:164](../../../iris/knowledge/wiki_command.py#L164) c11 | _save_flags | iris/knowledge/wiki_command.py:_wants_keep |
| [iris/knowledge/wiki_command.py:184](../../../iris/knowledge/wiki_command.py#L184) c7 | parse_wiki_command | iris/knowledge/wiki_command.py:_wants_delete |
| [iris/knowledge/wiki_command.py:187](../../../iris/knowledge/wiki_command.py#L187) c7 | parse_wiki_command | iris/knowledge/wiki_command.py:_wants_list |
| [iris/knowledge/wiki_command.py:190](../../../iris/knowledge/wiki_command.py#L190) c7 | parse_wiki_command | iris/knowledge/wiki_command.py:_wants_open_note |
| [iris/knowledge/wiki_command.py:193](../../../iris/knowledge/wiki_command.py#L193) c7 | parse_wiki_command | iris/knowledge/wiki_command.py:_wants_create |
| [iris/knowledge/wiki_command.py:197](../../../iris/knowledge/wiki_command.py#L197) c18 | parse_wiki_command | iris/knowledge/wiki_save_intent.py:is_wiki_save_intent |
| [iris/knowledge/wiki_command.py:227](../../../iris/knowledge/wiki_command.py#L227) c39 | parse_wiki_command | iris/knowledge/wiki_command.py:_wants_translate |
| [iris/knowledge/wiki_command.py:230](../../../iris/knowledge/wiki_command.py#L230) c13 | parse_wiki_command | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [iris/knowledge/wiki_filing.py:68](../../../iris/knowledge/wiki_filing.py#L68) c15 | file_user_note | iris/knowledge/wiki_filing.py:_explicit_rel |
| [iris/knowledge/wiki_filing.py:75](../../../iris/knowledge/wiki_filing.py#L75) c19 | file_user_note | iris/knowledge/wiki_classify.py:classify_note |
| [iris/knowledge/wiki_filing.py:137](../../../iris/knowledge/wiki_filing.py#L137) c22 | filing_kwargs | iris/knowledge/wiki_filing.py:open_classifier |
| [iris/knowledge/wiki_import_ops.py:80](../../../iris/knowledge/wiki_import_ops.py#L80) c12 | save_answer_to_wiki | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/wiki_import_ops.py:141](../../../iris/knowledge/wiki_import_ops.py#L141) c12 | import_to_wiki | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/wiki_ops.py:256](../../../iris/knowledge/wiki_ops.py#L256) c16 | execute_wiki_command | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/wiki_ops.py:299](../../../iris/knowledge/wiki_ops.py#L299) c16 | execute_wiki_command | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/wiki_ops.py:326](../../../iris/knowledge/wiki_ops.py#L326) c16 | execute_wiki_command | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/wiki_save_intent.py:130](../../../iris/knowledge/wiki_save_intent.py#L130) c11 | parse_wiki_save_request | iris/knowledge/wiki_save_intent.py:is_wiki_save_intent |
| [iris/knowledge/wiki_save_intent.py:157](../../../iris/knowledge/wiki_save_intent.py#L157) c26 | parse_wiki_save_request | iris/knowledge/wiki_save_intent.py:wants_summarize |
| [iris/learning/skill_router.py:89](../../../iris/learning/skill_router.py#L89) c13 | match_skill | iris/learning/skill_router.py:extract_values |
| [iris/learning/skill_router.py:98](../../../iris/learning/skill_router.py#L98) c55 | match_skill | iris/learning/skill_router.py:_app_bonus |
| [iris/mcp/native_manager.py:569](../../../iris/mcp/native_manager.py#L569) c26 | _operate | iris/mcp/native_manager.py:_validate_arguments |
| [iris/mcp/native_manager.py:601](../../../iris/mcp/native_manager.py#L601) c31 | <module> | iris/mcp/native_manager.py:_operate |
| [iris/runtime/attachment_context.py:288](../../../iris/runtime/attachment_context.py#L288) c12 | _relevant_chunks | iris/runtime/attachment_context.py:query_terms |
| [iris/runtime/attachment_context.py:445](../../../iris/runtime/attachment_context.py#L445) c90 | _read | iris/runtime/attachment_context.py:query_terms |
| [iris/runtime/attachment_context.py:458](../../../iris/runtime/attachment_context.py#L458) c20 | _read | iris/runtime/attachment_context.py:query_terms |
| [iris/runtime/attachment_store.py:399](../../../iris/runtime/attachment_store.py#L399) c16 | AttachmentStore.search_attached_files | iris/runtime/attachment_context.py:query_terms |
| [iris/runtime/chat_context.py:220](../../../iris/runtime/chat_context.py#L220) c30 | compact | iris/runtime/chat_context.py:_summary |
| [iris/runtime/todo_evidence_ledger.py:54](../../../iris/runtime/todo_evidence_ledger.py#L54) c20 | HostEvidenceLedger.resolve_token | iris/runtime/todo_evidence_ledger.py:HostEvidenceLedger._checked |
| [iris/runtime/todo_evidence_ledger.py:73](../../../iris/runtime/todo_evidence_ledger.py#L73) c20 | HostEvidenceLedger.verify | iris/runtime/todo_evidence_ledger.py:HostEvidenceLedger._checked |
| [iris/runtime/todo_evidence_ledger.py:82](../../../iris/runtime/todo_evidence_ledger.py#L82) c12 | HostEvidenceLedger.consume | iris/runtime/todo_evidence_ledger.py:HostEvidenceLedger.verify |
| [iris/runtime/tool_force.py:52](../../../iris/runtime/tool_force.py#L52) c16 | tool_activity | iris/runtime/tool_force.py:is_exit_tool_name |
| [iris/runtime/tool_force.py:56](../../../iris/runtime/tool_force.py#L56) c49 | tool_activity | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/runtime/tool_force.py:65](../../../iris/runtime/tool_force.py#L65) c7 | side_effect_goal | iris/ui/chat/file_write_claim.py:file_create_goal |
| [iris/runtime/tool_force.py:72](../../../iris/runtime/tool_force.py#L72) c11 | unwrap_respond_payload | iris/runtime/tool_force.py:is_exit_tool_name |
| [iris/runtime/tool_force.py:107](../../../iris/runtime/tool_force.py#L107) c11 | honesty_rejects_side_effect_success | iris/runtime/tool_force.py:side_effect_goal |
| [iris/runtime/turn_followthrough.py:101](../../../iris/runtime/turn_followthrough.py#L101) c7 | decide_followthrough | iris/runtime/turn_followthrough.py:_asks_choice |
| [iris/runtime/turn_followthrough.py:104](../../../iris/runtime/turn_followthrough.py#L104) c54 | decide_followthrough | iris/runtime/turn_followthrough.py:_promises_more |
| [iris/runtime/turn_followthrough.py:106](../../../iris/runtime/turn_followthrough.py#L106) c7 | decide_followthrough | iris/runtime/turn_followthrough.py:_relocate_goal |
| [iris/runtime/turn_followthrough.py:106](../../../iris/runtime/turn_followthrough.py#L106) c34 | decide_followthrough | iris/runtime/turn_followthrough.py:_claims_done |
| [iris/runtime/turn_followthrough.py:109](../../../iris/runtime/turn_followthrough.py#L109) c7 | decide_followthrough | iris/runtime/turn_followthrough.py:_relocate_goal |
| [iris/runtime/turn_followthrough.py:109](../../../iris/runtime/turn_followthrough.py#L109) c53 | decide_followthrough | iris/runtime/turn_followthrough.py:_claims_done |
| [iris/runtime/turn_followthrough.py:111](../../../iris/runtime/turn_followthrough.py#L111) c30 | decide_followthrough | iris/runtime/turn_followthrough.py:_wiki_save_goal |
| [iris/runtime/turn_followthrough.py:111](../../../iris/runtime/turn_followthrough.py#L111) c58 | decide_followthrough | iris/runtime/turn_followthrough.py:_claims_done |
| [iris/runtime/turn_followthrough.py:137](../../../iris/runtime/turn_followthrough.py#L137) c11 | _wiki_save_goal | iris/knowledge/wiki_claim.py:wiki_work_goal |
| [iris/runtime/turn_followthrough.py:143](../../../iris/runtime/turn_followthrough.py#L143) c11 | _relocate_goal | iris/knowledge/wiki_claim.py:relocate_goal |
| [iris/runtime/turn_verify.py:63](../../../iris/runtime/turn_verify.py#L63) c15 | verify_file_create_turn | iris/ui/chat/file_write_claim.py:turn_write_evidence |
| [iris/runtime/turn_verify.py:78](../../../iris/runtime/turn_verify.py#L78) c11 | verify_file_create_turn | iris/ui/chat/file_write_claim.py:settle_completion_claim |
| [iris/runtime/turn_verify.py:88](../../../iris/runtime/turn_verify.py#L88) c16 | verify_file_create_turn | iris/ui/chat/file_write_claim.py:file_create_goal |
| [iris/runtime/turn_verify.py:99](../../../iris/runtime/turn_verify.py#L99) c25 | verify_file_create_turn | iris/runtime/tool_force.py:honesty_rejects_side_effect_success |
| [iris/runtime/user_turn_dispatcher.py:87](../../../iris/runtime/user_turn_dispatcher.py#L87) c8 | UserTurnDispatcher.submit | iris/runtime/user_turn_dispatcher.py:UserTurnDispatcher._enqueue |
| [iris/runtime/user_turn_dispatcher.py:105](../../../iris/runtime/user_turn_dispatcher.py#L105) c8 | UserTurnDispatcher.finish_active_turn | iris/runtime/user_turn_dispatcher.py:UserTurnDispatcher._promote |
| [iris/runtime/voice_intents.py:306](../../../iris/runtime/voice_intents.py#L306) c22 | prompts_for | iris/runtime/voice_intents.py:allowed_intents |
| [iris/runtime/voice_intents.py:316](../../../iris/runtime/voice_intents.py#L316) c11 | _match_spec | iris/runtime/voice_intents.py:normalize |
| [iris/runtime/voice_intents.py:316](../../../iris/runtime/voice_intents.py#L316) c34 | _match_spec | iris/runtime/voice_intents.py:normalize |
| [iris/runtime/voice_intents.py:319](../../../iris/runtime/voice_intents.py#L319) c27 | _match_spec | iris/runtime/voice_intents.py:normalize |
| [iris/runtime/voice_intents.py:334](../../../iris/runtime/voice_intents.py#L334) c22 | _match_spec | iris/runtime/voice_intents.py:normalize |
| [iris/runtime/voice_intents.py:363](../../../iris/runtime/voice_intents.py#L363) c11 | match_intent | iris/runtime/voice_intents.py:normalize |
| [iris/runtime/voice_intents.py:367](../../../iris/runtime/voice_intents.py#L367) c20 | match_intent | iris/runtime/voice_intents.py:allowed_intents |
| [iris/runtime/voice_intents.py:372](../../../iris/runtime/voice_intents.py#L372) c16 | match_intent | iris/runtime/voice_intents.py:_match_spec |
| [iris/storage/execution_history.py:140](../../../iris/storage/execution_history.py#L140) c19 | ExecutionHistory.recorder.record | iris/storage/execution_history.py:ExecutionHistory.event |
| [iris/storage/execution_history.py:171](../../../iris/storage/execution_history.py#L171) c8 | ExecutionHistory.start | iris/storage/execution_history.py:ExecutionHistory.event |
| [iris/storage/execution_history.py:209](../../../iris/storage/execution_history.py#L209) c8 | ExecutionHistory.finish | iris/storage/execution_history.py:ExecutionHistory.event |
| [iris/system/bound_inspect.py:78](../../../iris/system/bound_inspect.py#L78) c24 | _ensure_under_root | iris/system/project_ops.py:resolve_under_root |
| [iris/system/github_extension_install.py:231](../../../iris/system/github_extension_install.py#L231) c12 | install_from_request | iris/system/github_extension_install.py:_mcp_specs |
| [iris/system/github_extension_install.py:1049](../../../iris/system/github_extension_install.py#L1049) c15 | _mcp_specs | iris/system/github_extension_install.py:_spec_from_readme |
| [iris/system/github_extension_install.py:1076](../../../iris/system/github_extension_install.py#L1076) c15 | _specs_from_mcp_json | iris/system/github_extension_install.py:_spec_from_block |
| [iris/system/github_extension_install.py:1113](../../../iris/system/github_extension_install.py#L1113) c15 | _specs_from_server_json | iris/system/github_extension_install.py:_spec_from_block |
| [iris/system/github_extension_install.py:1129](../../../iris/system/github_extension_install.py#L1129) c15 | _spec_from_package | iris/system/github_extension_install.py:_spec_from_block |
| [iris/system/github_extension_install.py:1138](../../../iris/system/github_extension_install.py#L1138) c11 | _spec_from_package | iris/system/github_extension_install.py:_spec_from_block |
| [iris/system/github_extension_install.py:1139](../../../iris/system/github_extension_install.py#L1139) c28 | _spec_from_package | iris/system/github_extension_install.py:_readme_requires_dir |
| [iris/system/github_extension_install.py:1173](../../../iris/system/github_extension_install.py#L1173) c11 | _spec_from_readme | iris/system/github_extension_install.py:_spec_from_block |
| [iris/system/iris_agent_control_sync.py:1092](../../../iris/system/iris_agent_control_sync.py#L1092) c24 | sync_iris_control | iris/system/iris_agent_tool_choice.py:apply_iris_agent_tool_choice_overlay |
| [iris/system/iris_agent_control_sync.py:1119](../../../iris/system/iris_agent_control_sync.py#L1119) c16 | sync_iris_control | iris/system/iris_agent_memory_nudge.py:ensure_memory_nudge |
| [iris/system/iris_agent_memory_nudge.py:220](../../../iris/system/iris_agent_memory_nudge.py#L220) c68 | ensure_memory_nudge | iris/system/iris_agent_memory_nudge.py:_nudge_block |
| [iris/system/iris_agent_memory_nudge.py:228](../../../iris/system/iris_agent_memory_nudge.py#L228) c10 | <module> | iris/system/iris_agent_memory_nudge.py:ensure_memory_nudge |
| [iris/system/project_ops.py:159](../../../iris/system/project_ops.py#L159) c11 | pick_similar_project | iris/system/project_ops.py:find_similar_projects |
| [iris/system/project_ops.py:173](../../../iris/system/project_ops.py#L173) c26 | best_similar_project | iris/system/project_ops.py:pick_similar_project |
| [iris/system/project_ops.py:285](../../../iris/system/project_ops.py#L285) c23 | write_project_file | iris/system/project_ops.py:resolve_under_root |
| [iris/system/project_ops.py:312](../../../iris/system/project_ops.py#L312) c23 | read_project_file | iris/system/project_ops.py:resolve_under_root |
| [iris/system/project_ops.py:522](../../../iris/system/project_ops.py#L522) c31 | resolve_delete_target | iris/system/project_ops.py:resolve_under_root |
| [iris/system/project_ops.py:553](../../../iris/system/project_ops.py#L553) c13 | resolve_delete_target | iris/system/project_ops.py:dangerous_delete_reason |
| [iris/system/project_ops.py:566](../../../iris/system/project_ops.py#L566) c26 | delete_project_path | iris/system/project_ops.py:resolve_delete_target |
| [iris/system/project_ops.py:584](../../../iris/system/project_ops.py#L584) c27 | rename_project_file | iris/system/project_ops.py:resolve_under_root |
| [iris/system/project_ops.py:585](../../../iris/system/project_ops.py#L585) c29 | rename_project_file | iris/system/project_ops.py:resolve_under_root |
| [iris/system/project_ops.py:613](../../../iris/system/project_ops.py#L613) c23 | write_project_file_stream | iris/system/project_ops.py:resolve_under_root |
| [iris/system/project_ops.py:1126](../../../iris/system/project_ops.py#L1126) c13 | plan_run | iris/system/project_ops.py:build_run_command |
| [iris/system/project_ops.py:1402](../../../iris/system/project_ops.py#L1402) c15 | <module> | iris/system/project_ops.py:find_similar_projects |
| [iris/system/project_ops.py:1405](../../../iris/system/project_ops.py#L1405) c29 | <module> | iris/system/project_ops.py:pick_similar_project |
| [iris/system/project_ops.py:1417](../../../iris/system/project_ops.py#L1417) c14 | <module> | iris/system/project_ops.py:build_run_command |
| [iris/system/project_ops.py:1426](../../../iris/system/project_ops.py#L1426) c15 | <module> | iris/system/project_ops.py:default_generated_rel_path |
| [iris/system/project_ops.py:1448](../../../iris/system/project_ops.py#L1448) c22 | <module> | iris/system/project_ops.py:dangerous_delete_reason |
| [iris/system/project_ops.py:1450](../../../iris/system/project_ops.py#L1450) c22 | <module> | iris/system/project_ops.py:dangerous_delete_reason |
| [iris/ui/chat/file_write_claim.py:93](../../../iris/ui/chat/file_write_claim.py#L93) c68 | file_create_goal | iris/ui/chat/file_write_claim.py:requires_file_execution |
| [iris/ui/chat/file_write_claim.py:146](../../../iris/ui/chat/file_write_claim.py#L146) c11 | plan_local_file_writes | iris/ui/chat/file_write_claim.py:file_create_goal |
| [iris/ui/chat/file_write_claim.py:148](../../../iris/ui/chat/file_write_claim.py#L148) c12 | plan_local_file_writes | iris/ui/chat/file_write_claim.py:named_rel_paths |
| [iris/ui/chat/file_write_claim.py:153](../../../iris/ui/chat/file_write_claim.py#L153) c26 | plan_local_file_writes | iris/ui/chat/file_write_claim.py:named_rel_paths |
| [iris/ui/chat/file_write_claim.py:213](../../../iris/ui/chat/file_write_claim.py#L213) c15 | settle_completion_claim | iris/ui/chat/file_write_claim.py:turn_write_evidence |
| [iris/ui/chat/file_write_claim.py:220](../../../iris/ui/chat/file_write_claim.py#L220) c11 | settle_completion_claim | iris/ui/chat/file_write_claim.py:contains_completion_claim |
| [iris/ui/chat/file_write_claim.py:290](../../../iris/ui/chat/file_write_claim.py#L290) c11 | prepare_image_code_pipe | iris/ui/chat/file_write_claim.py:image_write_request |
| [iris/ui/chat/file_write_claim.py:320](../../../iris/ui/chat/file_write_claim.py#L320) c18 | extracted_code | iris/ui/chat/file_write_claim.py:contains_completion_claim |
| [iris/ui/chat/file_write_claim.py:340](../../../iris/ui/chat/file_write_claim.py#L340) c11 | commit_extracted_code | iris/ui/chat/file_write_claim.py:verified_write_path |
| [iris/ui/chat/file_write_claim.py:363](../../../iris/ui/chat/file_write_claim.py#L363) c11 | apply_image_code_pipe | iris/ui/chat/file_write_claim.py:prepare_image_code_pipe |
| [iris/ui/chat/file_write_claim.py:381](../../../iris/ui/chat/file_write_claim.py#L381) c14 | apply_image_code_pipe | iris/ui/chat/file_write_claim.py:commit_extracted_code |
| [iris/ui/chat/name_plan.py:175](../../../iris/ui/chat/name_plan.py#L175) c17 | resolve_create_rel_path | iris/ui/chat/file_write_claim.py:named_rel_paths |
| [iris/ui/chat/name_plan.py:180](../../../iris/ui/chat/name_plan.py#L180) c26 | resolve_create_rel_path | iris/ui/chat/file_write_claim.py:named_rel_paths |
| [iris/ui/chat/name_plan.py:184](../../../iris/ui/chat/name_plan.py#L184) c11 | resolve_create_rel_path | iris/ui/chat/file_write_claim.py:file_create_goal |
| [iris/ui/chat/name_plan.py:187](../../../iris/ui/chat/name_plan.py#L187) c11 | resolve_create_rel_path | iris/ui/chat/name_plan.py:infer_english_stem |
| [iris/ui/chat/no_toolcalls_gate.py:54](../../../iris/ui/chat/no_toolcalls_gate.py#L54) c7 | tool_intent_utterance | iris/runtime/tool_force.py:side_effect_goal |
| [iris/ui/chat/no_toolcalls_gate.py:77](../../../iris/ui/chat/no_toolcalls_gate.py#L77) c11 | turn_notice | iris/ui/chat/no_toolcalls_gate.py:tool_intent_utterance |
| [iris/ui/control_actions/agent_turn.py:35](../../../iris/ui/control_actions/agent_turn.py#L35) c16 | register_agent_turn_actions.note_export_pdf | iris/knowledge/pdf_export.py:save_pdf |
| [iris/ui/control_actions/agent_turn.py:36](../../../iris/ui/control_actions/agent_turn.py#L36) c19 | register_agent_turn_actions.note_export_pdf | iris/knowledge/pdf_export.py:verify_pdf_file |
| [iris/ui/control_actions/attachment.py:60](../../../iris/ui/control_actions/attachment.py#L60) c38 | register_attachment_actions.project_import_attachment | iris/system/project_ops.py:resolve_under_root |
| [iris/ui/control_actions/ide.py:252](../../../iris/ui/control_actions/ide.py#L252) c40 | register_ide_actions.ide_open_file | iris/system/project_ops.py:resolve_under_root |
| [iris/ui/control_actions/project.py:137](../../../iris/ui/control_actions/project.py#L137) c40 | project_write_file | iris/system/project_ops.py:resolve_under_root |
| [iris/ui/control_actions/project.py:200](../../../iris/ui/control_actions/project.py#L200) c44 | project_write_file | iris/system/project_ops.py:resolve_under_root |
| [iris/ui/control_actions/project.py:220](../../../iris/ui/control_actions/project.py#L220) c36 | project_write_file | iris/system/project_ops.py:resolve_under_root |
| [iris/ui/control_actions/project.py:435](../../../iris/ui/control_actions/project.py#L435) c15 | project_run | iris/system/project_ops.py:plan_run |
| [iris/ui/control_actions/project.py:791](../../../iris/ui/control_actions/project.py#L791) c31 | project_delete | iris/system/project_ops.py:resolve_delete_target |
| [iris/ui/control_actions/project.py:843](../../../iris/ui/control_actions/project.py#L843) c35 | project_rename_file | iris/system/project_ops.py:resolve_under_root |
| [iris/ui/control_actions/project.py:844](../../../iris/ui/control_actions/project.py#L844) c37 | project_rename_file | iris/system/project_ops.py:resolve_under_root |
| [iris/ui/control_actions/project.py:874](../../../iris/ui/control_actions/project.py#L874) c37 | project_rename_file | iris/system/project_ops.py:resolve_under_root |
| [iris/ui/control_actions/project.py:919](../../../iris/ui/control_actions/project.py#L919) c15 | register_project_actions.project_find_similar | iris/system/project_ops.py:find_similar_projects |
| [iris/ui/control_actions/project.py:943](../../../iris/ui/control_actions/project.py#L943) c29 | register_project_actions.project_open_similar | iris/system/project_ops.py:pick_similar_project |
| [iris/ui/control_actions/wiki.py:155](../../../iris/ui/control_actions/wiki.py#L155) c11 | _wiki_filing | iris/knowledge/wiki_filing.py:filing_kwargs |
| [iris/ui/control_actions/wiki.py:273](../../../iris/ui/control_actions/wiki.py#L273) c18 | register_wiki_actions.wiki_write | iris/knowledge/wiki_save_intent.py:reject_attachment_rewrite |
| [iris/ui/control_actions/wiki.py:298](../../../iris/ui/control_actions/wiki.py#L298) c20 | register_wiki_actions.wiki_write | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/ui/control_actions/wiki.py:630](../../../iris/ui/control_actions/wiki.py#L630) c27 | register_wiki_actions.wiki_search | iris/knowledge/wiki_filing.py:open_classifier |
| [iris/ui/control_actions/wiki.py:774](../../../iris/ui/control_actions/wiki.py#L774) c21 | register_wiki_actions.wiki_reprocess | iris/knowledge/wiki_filing.py:filing_kwargs |
| [iris/ui/wiki_turn.py:23](../../../iris/ui/wiki_turn.py#L23) c14 | try_wiki_command | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/ui/wiki_turn.py:32](../../../iris/ui/wiki_turn.py#L32) c4 | try_wiki_command | iris/ui/wiki_turn.py:_start |
| [iris/ui/wiki_turn.py:169](../../../iris/ui/wiki_turn.py#L169) c15 | _filing | iris/knowledge/wiki_filing.py:filing_kwargs |
| [iris/ui/window/main_window.py:2203](../../../iris/ui/window/main_window.py#L2203) c22 | MainWindow._refresh_context_gauge | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [iris/ui/window/main_window.py:3338](../../../iris/ui/window/main_window.py#L3338) c19 | MainWindow._handoff_messages_for | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [iris/ui/window/main_window.py:3608](../../../iris/ui/window/main_window.py#L3608) c18 | MainWindow._compact_chat_context | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [iris/ui/window/main_window.py:3613](../../../iris/ui/window/main_window.py#L3613) c18 | MainWindow._compact_chat_context | iris/runtime/chat_context.py:compact |
| [iris/ui/window/main_window.py:3914](../../../iris/ui/window/main_window.py#L3914) c16 | MainWindow._handle_voice_command | iris/runtime/voice_intents.py:match_intent |
| [iris/ui/window/main_window.py:4456](../../../iris/ui/window/main_window.py#L4456) c15 | MainWindow._gate_chat_completion | iris/runtime/turn_verify.py:verify_file_create_turn |
| [iris/ui/window/main_window.py:4470](../../../iris/ui/window/main_window.py#L4470) c14 | MainWindow._write_fenced_once | iris/system/project_ops.py:default_generated_rel_path |
| [iris/ui/window/main_window.py:4641](../../../iris/ui/window/main_window.py#L4641) c14 | MainWindow._try_local_extension_install | iris/system/github_extension_install.py:parse_extension_request |
| [iris/ui/window/main_window.py:4658](../../../iris/ui/window/main_window.py#L4658) c22 | MainWindow._try_local_extension_install | iris/system/github_extension_install.py:parse_secret_reply |
| [iris/ui/window/main_window.py:4669](../../../iris/ui/window/main_window.py#L4669) c28 | MainWindow._try_local_extension_install | iris/system/github_extension_install.py:parse_dir_reply |
| [iris/ui/window/main_window.py:4781](../../../iris/ui/window/main_window.py#L4781) c15 | MainWindow._try_local_pinned_status | iris/ui/window/main_window.py:is_pinned_status_question |
| [iris/ui/window/main_window.py:4821](../../../iris/ui/window/main_window.py#L4821) c16 | MainWindow._try_local_skill_run | iris/learning/skill_router.py:match_skill |
| [iris/ui/window/main_window.py:4885](../../../iris/ui/window/main_window.py#L4885) c14 | MainWindow._try_local_wiki_save | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [iris/ui/window/main_window.py:4889](../../../iris/ui/window/main_window.py#L4889) c18 | MainWindow._try_local_wiki_save | iris/knowledge/wiki_save_intent.py:followup_wiki_save |
| [iris/ui/window/main_window.py:4912](../../../iris/ui/window/main_window.py#L4912) c12 | MainWindow._try_local_wiki_save | iris/ui/window/main_window.py:MainWindow._start_wiki_import_async |
| [iris/ui/window/main_window.py:4917](../../../iris/ui/window/main_window.py#L4917) c21 | MainWindow._try_local_wiki_save | iris/knowledge/wiki_filing.py:filing_kwargs |
| [iris/ui/window/main_window.py:4992](../../../iris/ui/window/main_window.py#L4992) c15 | MainWindow._try_local_pdf_save | iris/knowledge/pdf_export.py:is_pdf_save_intent |
| [iris/ui/window/main_window.py:5017](../../../iris/ui/window/main_window.py#L5017) c16 | MainWindow._try_local_pdf_save | iris/knowledge/pdf_export.py:output_path_for |
| [iris/ui/window/main_window.py:5148](../../../iris/ui/window/main_window.py#L5148) c15 | MainWindow._execute_user_turn_body | iris/knowledge/wiki_save_intent.py:keep_wiki_batch |
| [iris/ui/window/main_window.py:5158](../../../iris/ui/window/main_window.py#L5158) c15 | MainWindow._execute_user_turn_body | iris/ui/wiki_turn.py:wiki_requests_go_to_hermes |
| [iris/ui/window/main_window.py:5158](../../../iris/ui/window/main_window.py#L5158) c48 | MainWindow._execute_user_turn_body | iris/ui/wiki_turn.py:try_wiki_command |
| [iris/ui/window/main_window.py:5161](../../../iris/ui/window/main_window.py#L5161) c11 | MainWindow._execute_user_turn_body | iris/ui/wiki_turn.py:local_document_wiki_save_enabled |
| [iris/ui/window/main_window.py:5161](../../../iris/ui/window/main_window.py#L5161) c50 | MainWindow._execute_user_turn_body | iris/ui/window/main_window.py:MainWindow._try_local_wiki_save |
| [iris/ui/window/main_window.py:5167](../../../iris/ui/window/main_window.py#L5167) c11 | MainWindow._execute_user_turn_body | iris/ui/window/main_window.py:MainWindow._try_local_pinned_status |
| [iris/ui/window/main_window.py:5170](../../../iris/ui/window/main_window.py#L5170) c15 | MainWindow._execute_user_turn_body | iris/ui/window/main_window.py:MainWindow._try_local_skill_run |
| [iris/ui/window/main_window.py:5173](../../../iris/ui/window/main_window.py#L5173) c15 | MainWindow._execute_user_turn_body | iris/runtime/agent_local_gate.py:iris_agent_owns_local_intents |
| [iris/ui/window/main_window.py:5175](../../../iris/ui/window/main_window.py#L5175) c15 | MainWindow._execute_user_turn_body | iris/ui/window/main_window.py:MainWindow._try_local_extension_install |
| [iris/ui/window/main_window.py:5178](../../../iris/ui/window/main_window.py#L5178) c15 | MainWindow._execute_user_turn_body | iris/ui/window/main_window.py:MainWindow._try_local_ide_control |
| [iris/ui/window/main_window.py:5181](../../../iris/ui/window/main_window.py#L5181) c19 | MainWindow._execute_user_turn_body | iris/ui/wiki_turn.py:wiki_requests_go_to_hermes |
| [iris/ui/window/main_window.py:5181](../../../iris/ui/window/main_window.py#L5181) c52 | MainWindow._execute_user_turn_body | iris/ui/window/main_window.py:MainWindow._try_local_wiki_save |
| [iris/ui/window/main_window.py:5183](../../../iris/ui/window/main_window.py#L5183) c15 | MainWindow._execute_user_turn_body | iris/ui/window/main_window.py:MainWindow._try_local_pdf_save |
| [iris/ui/window/main_window.py:5185](../../../iris/ui/window/main_window.py#L5185) c15 | MainWindow._execute_user_turn_body | iris/ui/window/main_window.py:MainWindow._try_local_extension_install |
| [iris/ui/window/main_window.py:5187](../../../iris/ui/window/main_window.py#L5187) c15 | MainWindow._execute_user_turn_body | iris/ui/window/main_window.py:MainWindow._try_local_workspace_control |
| [iris/ui/window/main_window.py:5351](../../../iris/ui/window/main_window.py#L5351) c15 | MainWindow._continue_user_turn_bound | iris/knowledge/material_excerpt.py:turn_should_read_materials |
| [iris/ui/window/main_window.py:5509](../../../iris/ui/window/main_window.py#L5509) c8 | MainWindow._commit_recorded_user_turn_bound | iris/ui/window/main_window.py:MainWindow._with_past_chats |
| [iris/ui/window/main_window.py:5538](../../../iris/ui/window/main_window.py#L5538) c30 | MainWindow._with_past_chats | iris/knowledge/answer_grounding.py:classify_turn |
| [iris/ui/window/main_window.py:5539](../../../iris/ui/window/main_window.py#L5539) c46 | MainWindow._with_past_chats | iris/knowledge/answer_grounding.py:turn_has_grounding_material |
| [iris/ui/window/main_window.py:5543](../../../iris/ui/window/main_window.py#L5543) c33 | MainWindow._with_past_chats | iris/knowledge/answer_grounding.py:wants_wiki_lookup |
| [iris/ui/window/main_window.py:5544](../../../iris/ui/window/main_window.py#L5544) c33 | MainWindow._with_past_chats | iris/knowledge/answer_grounding.py:wants_iris_structure |
| [iris/ui/window/main_window.py:5737](../../../iris/ui/window/main_window.py#L5737) c19 | MainWindow._launch_chat_turn_bound | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [iris/ui/window/main_window.py:6165](../../../iris/ui/window/main_window.py#L6165) c11 | MainWindow._fire_followthrough | iris/ui/chat/file_write_claim.py:file_create_goal |
| [iris/ui/window/main_window.py:6193](../../../iris/ui/window/main_window.py#L6193) c19 | MainWindow._maybe_followthrough | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/ui/window/main_window.py:6268](../../../iris/ui/window/main_window.py#L6268) c28 | MainWindow._on_hermes_tool_progress_for_turn | iris/runtime/tool_force.py:tool_activity |
| [iris/ui/window/main_window.py:6509](../../../iris/ui/window/main_window.py#L6509) c20 | MainWindow._on_hermes_tool_progress | iris/runtime/tool_force.py:tool_activity |
| [iris/ui/window/main_window.py:6667](../../../iris/ui/window/main_window.py#L6667) c17 | MainWindow._maybe_local_file_create_write | iris/runtime/turn_verify.py:verify_file_create_turn |
| [iris/ui/window/main_window.py:6706](../../../iris/ui/window/main_window.py#L6706) c26 | MainWindow._maybe_local_file_create_write | iris/ui/chat/file_write_claim.py:turn_write_evidence |
| [iris/ui/window/main_window.py:6718](../../../iris/ui/window/main_window.py#L6718) c17 | MainWindow._run_file_create_verify_turn | iris/runtime/turn_verify.py:verify_file_create_turn |
| [iris/ui/window/main_window.py:6739](../../../iris/ui/window/main_window.py#L6739) c21 | MainWindow._on_chat_finished | iris/ui/chat/no_toolcalls_gate.py:turn_notice |
| [iris/ui/window/main_window.py:6924](../../../iris/ui/window/main_window.py#L6924) c14 | MainWindow._live_vibe_open_target | iris/system/project_ops.py:default_generated_rel_path |
| [iris/ui/window/main_window.py:6926](../../../iris/ui/window/main_window.py#L6926) c40 | MainWindow._live_vibe_open_target | iris/system/project_ops.py:resolve_under_root |
| [iris/ui/window/main_window.py:7007](../../../iris/ui/window/main_window.py#L7007) c31 | MainWindow._try_reveal_local_vibe_code | iris/runtime/agent_local_gate.py:iris_agent_owns_local_intents |
| [iris/ui/window/main_window.py:7007](../../../iris/ui/window/main_window.py#L7007) c94 | MainWindow._try_reveal_local_vibe_code | iris/system/project_ops.py:is_run_request |
| [iris/ui/window/main_window.py:7046](../../../iris/ui/window/main_window.py#L7046) c18 | MainWindow._try_reveal_local_vibe_code | iris/system/project_ops.py:default_generated_rel_path |
| [iris/ui/window/main_window.py:7429](../../../iris/ui/window/main_window.py#L7429) c11 | MainWindow._submit_voice_turn | iris/ui/window/main_window.py:MainWindow._should_dedupe_voice_text |
| [iris/ui/window/main_window.py:7433](../../../iris/ui/window/main_window.py#L7433) c11 | MainWindow._submit_voice_turn | iris/ui/window/main_window.py:MainWindow._is_self_echo_transcript |
| [iris/ui/window/main_window.py:7441](../../../iris/ui/window/main_window.py#L7441) c11 | MainWindow._submit_voice_turn | iris/ui/window/main_window.py:MainWindow._is_voice_stop_intent |
| [iris/ui/window/main_window.py:7448](../../../iris/ui/window/main_window.py#L7448) c23 | MainWindow._submit_voice_turn | iris/ui/window/main_window.py:MainWindow._strip_wake_word |
| [iris/ui/window/main_window.py:7899](../../../iris/ui/window/main_window.py#L7899) c8 | MainWindow._on_stt_finished | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [iris/ui/window/main_window.py:9519](../../../iris/ui/window/main_window.py#L9519) c20 | MainWindow._chat_messages_with_project_context | iris/runtime/chat_context.py:task_state |
| [iris/ui/workers/material_read_worker.py:47](../../../iris/ui/workers/material_read_worker.py#L47) c20 | MaterialReadWorker.run | iris/knowledge/material_excerpt.py:build_material_block |
| [iris/ui/workers/past_chats_worker.py:117](../../../iris/ui/workers/past_chats_worker.py#L117) c24 | PastChatsWorker.run | iris/knowledge/answer_grounding.py:today_search |
| [iris/ui/workers/pdf_export_worker.py:28](../../../iris/ui/workers/pdf_export_worker.py#L28) c21 | PdfExportWorker.run | iris/knowledge/pdf_export.py:save_pdf |
| [iris/ui/workers/wiki_import_worker.py:80](../../../iris/ui/workers/wiki_import_worker.py#L80) c25 | WikiImportWorker.run | iris/knowledge/wiki_filing.py:filing_kwargs |
| [iris/ui/workers/wiki_import_worker.py:193](../../../iris/ui/workers/wiki_import_worker.py#L193) c25 | WikiCommandWorker.run | iris/knowledge/wiki_filing.py:filing_kwargs |
| [services/voice_runtime/tts_service.py:209](../../../services/voice_runtime/tts_service.py#L209) c15 | TTSService.resolve_tone | services/voice_runtime/tone_router.py:classify_text_tone |
| [vendor/iris-agent-core/agent/conversation_loop.py:1684](../../../vendor/iris-agent-core/agent/conversation_loop.py#L1684) c32 | _run_conversation_turn | vendor/iris-agent-core/agent/voice_turn_route.py:begin_voice_turn_route |
| [vendor/iris-agent-core/agent/skill_commands.py:377](../../../vendor/iris-agent-core/agent/skill_commands.py#L377) c14 | _build_skill_message | vendor/iris-agent-core/agent/skill_preprocessing.py:preprocess_skill_content |
| [vendor/iris-agent-core/agent/skill_preprocessing.py:95](../../../vendor/iris-agent-core/agent/skill_preprocessing.py#L95) c15 | expand_inline_shell._replace | vendor/iris-agent-core/agent/skill_preprocessing.py:run_inline_shell |
| [vendor/iris-agent-core/agent/skill_preprocessing.py:155](../../../vendor/iris-agent-core/agent/skill_preprocessing.py#L155) c18 | preprocess_skill_content | vendor/iris-agent-core/agent/skill_preprocessing.py:expand_inline_shell |
| [vendor/iris-agent-core/agent/turn_context.py:931](../../../vendor/iris-agent-core/agent/turn_context.py#L931) c15 | _memory_turn_start_and_prefetch | vendor/iris-agent-core/agent/memory_provider.py:is_trivial_prompt |
| [vendor/iris-agent-core/agent/turn_final_response.py:186](../../../vendor/iris-agent-core/agent/turn_final_response.py#L186) c16 | finish_text_response | vendor/iris-agent-core/agent/agent_runtime_helpers.py:intent_ack_continuation_mode |
| [vendor/iris-agent-core/agent/turn_final_response.py:199](../../../vendor/iris-agent-core/agent/turn_final_response.py#L199) c12 | finish_text_response | vendor/iris-agent-core/agent/agent_runtime_helpers.py:trailing_continue_intent |
| [vendor/iris-agent-core/agent/turn_final_response.py:200](../../../vendor/iris-agent-core/agent/turn_final_response.py#L200) c36 | finish_text_response | vendor/iris-agent-core/agent/agent_runtime_helpers.py:promoted_reasoning_announces_action |
| [vendor/iris-agent-core/agent/turn_final_response.py:212](../../../vendor/iris-agent-core/agent/turn_final_response.py#L212) c12 | finish_text_response | vendor/iris-agent-core/agent/agent_runtime_helpers.py:looks_like_degenerate_final |
| [vendor/iris-agent-core/agent/turn_stop_gates.py:161](../../../vendor/iris-agent-core/agent/turn_stop_gates.py#L161) c16 | apply_stop_gates | vendor/iris-agent-core/agent/turn_stop_gates.py:_late_lsp_verdicts |
| [vendor/iris-agent-core/agent/turn_stop_gates.py:178](../../../vendor/iris-agent-core/agent/turn_stop_gates.py#L178) c20 | apply_stop_gates | vendor/iris-agent-core/agent/turn_stop_gates.py:_verify_on_stop_nudge |
| [vendor/iris-agent-core/agent/turn_stop_gates.py:191](../../../vendor/iris-agent-core/agent/turn_stop_gates.py#L191) c21 | apply_stop_gates | vendor/iris-agent-core/agent/turn_stop_gates.py:_pre_verify_nudge |
| [vendor/iris-agent-core/agent/turn_stop_gates.py:202](../../../vendor/iris-agent-core/agent/turn_stop_gates.py#L202) c20 | apply_stop_gates | vendor/iris-agent-core/agent/turn_stop_gates.py:_kanban_stop_nudge |
| [vendor/iris-agent-core/agent/verification_stop.py:119](../../../vendor/iris-agent-core/agent/verification_stop.py#L119) c17 | _verification_snapshot | vendor/iris-agent-core/agent/verification_evidence.py:verification_status |
| [vendor/iris-agent-core/run_agent.py:916](../../../vendor/iris-agent-core/run_agent.py#L916) c19 | AIAgent._sync_external_memory_for_turn | vendor/iris-agent-core/agent/memory_provider.py:is_trivial_prompt |
| [vendor/iris-agent-core/tools/skills_tool_plugin.py:117](../../../vendor/iris-agent-core/tools/skills_tool_plugin.py#L117) c15 | _preprocess_skill | vendor/iris-agent-core/agent/skill_preprocessing.py:preprocess_skill_content |
| [vendor/iris-agent-core/tools/terminal_tool_result.py:199](../../../vendor/iris-agent-core/tools/terminal_tool_result.py#L199) c19 | _verification_evidence | vendor/iris-agent-core/agent/verification_evidence.py:record_terminal_result |

### 테스트·self-check 직접 호출

| 호출 위치 (column은 0-based) | 호출자 | 대상 |
|---|---|---|
| [docs/code-review/wave19-hotfix/phase-02/measure.py:43](../../../docs/code-review/wave19-hotfix/phase-02/measure.py#L43) c35 | main | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [iris/browser/_check_intent.py:47](../../../iris/browser/_check_intent.py#L47) c14 | _home_payload | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [iris/browser/_check_intent.py:133](../../../iris/browser/_check_intent.py#L133) c11 | main | iris/runtime/agent_local_gate.py:iris_agent_owns_local_intents |
| [iris/browser/_check_intent.py:134](../../../iris/browser/_check_intent.py#L134) c11 | main | iris/runtime/agent_local_gate.py:iris_agent_owns_local_intents |
| [iris/browser/_check_intent.py:148](../../../iris/browser/_check_intent.py#L148) c11 | main | iris/knowledge/answer_grounding.py:classify_turn |
| [iris/browser/_check_intent.py:149](../../../iris/browser/_check_intent.py#L149) c11 | main | iris/knowledge/answer_grounding.py:classify_turn |
| [iris/engine/_check_post_turn_end_stall.py:124](../../../iris/engine/_check_post_turn_end_stall.py#L124) c8 | main.hung_body | iris/engine/_sidecar_main.py:_run_agent_turn |
| [iris/engine/_check_post_turn_end_stall.py:141](../../../iris/engine/_check_post_turn_end_stall.py#L141) c8 | main.quick_body | iris/engine/_sidecar_main.py:_run_agent_turn |
| [iris/engine/_check_post_turn_end_stall.py:161](../../../iris/engine/_check_post_turn_end_stall.py#L161) c8 | main.flaky_body | iris/engine/_sidecar_main.py:_run_agent_turn |
| [iris/engine/_check_post_turn_end_stall.py:181](../../../iris/engine/_check_post_turn_end_stall.py#L181) c12 | main.file_body | iris/engine/_sidecar_main.py:_run_agent_turn |
| [iris/engine/_check_shell_assist_nudge.py:29](../../../iris/engine/_check_shell_assist_nudge.py#L29) c11 | _main | iris/engine/shell_assist_nudge.py:looks_like_shell_assist_target |
| [iris/engine/_check_shell_assist_nudge.py:30](../../../iris/engine/_check_shell_assist_nudge.py#L30) c11 | _main | iris/engine/shell_assist_nudge.py:looks_like_shell_assist_target |
| [iris/engine/_check_shell_assist_nudge.py:31](../../../iris/engine/_check_shell_assist_nudge.py#L31) c15 | _main | iris/engine/shell_assist_nudge.py:looks_like_shell_assist_target |
| [iris/engine/_check_shell_assist_nudge.py:32](../../../iris/engine/_check_shell_assist_nudge.py#L32) c15 | _main | iris/engine/shell_assist_nudge.py:looks_like_shell_assist_target |
| [iris/engine/_check_shell_assist_nudge.py:33](../../../iris/engine/_check_shell_assist_nudge.py#L33) c15 | _main | iris/engine/shell_assist_nudge.py:looks_like_shell_assist_target |
| [iris/engine/_check_shell_assist_nudge.py:56](../../../iris/engine/_check_shell_assist_nudge.py#L56) c11 | _main | iris/engine/diagram_tool_nudge.py:append_hint_to_last_tool_result |
| [iris/engine/_check_shell_assist_nudge.py:58](../../../iris/engine/_check_shell_assist_nudge.py#L58) c11 | _main | iris/engine/diagram_tool_nudge.py:append_hint_to_last_tool_result |
| [iris/engine/_check_tool_surface.py:35](../../../iris/engine/_check_tool_surface.py#L35) c35 | main | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [iris/engine/_check_tool_surface.py:54](../../../iris/engine/_check_tool_surface.py#L54) c12 | main | iris/engine/tool_surface.py:dispatch_iris_bridge |
| [iris/engine/_check_tool_surface.py:61](../../../iris/engine/_check_tool_surface.py#L61) c26 | main | iris/engine/tool_surface.py:dispatch_iris_bridge |
| [iris/engine/_check_tool_surface.py:64](../../../iris/engine/_check_tool_surface.py#L64) c25 | main | iris/engine/tool_surface.py:dispatch_iris_bridge |
| [iris/engine/_check_tool_use_line.py:56](../../../iris/engine/_check_tool_use_line.py#L56) c14 | main | iris/runtime/tool_force.py:tool_activity |
| [iris/engine/_check_tool_use_line.py:62](../../../iris/engine/_check_tool_use_line.py#L62) c11 | main | iris/runtime/tool_force.py:tool_activity |
| [iris/engine/_check_tool_use_line.py:67](../../../iris/engine/_check_tool_use_line.py#L67) c16 | main | iris/runtime/tool_force.py:tool_activity |
| [iris/engine/_check_tool_use_line.py:71](../../../iris/engine/_check_tool_use_line.py#L71) c12 | main | iris/runtime/tool_force.py:tool_activity |
| [iris/engine/diagram_tool_nudge.py:121](../../../iris/engine/diagram_tool_nudge.py#L121) c11 | _self_check | iris/engine/diagram_tool_nudge.py:looks_like_html_diagram_misuse |
| [iris/engine/diagram_tool_nudge.py:124](../../../iris/engine/diagram_tool_nudge.py#L124) c15 | _self_check | iris/engine/diagram_tool_nudge.py:looks_like_html_diagram_misuse |
| [iris/engine/diagram_tool_nudge.py:133](../../../iris/engine/diagram_tool_nudge.py#L133) c11 | _self_check | iris/engine/diagram_tool_nudge.py:append_hint_to_last_tool_result |
| [iris/engine/diagram_tool_nudge.py:135](../../../iris/engine/diagram_tool_nudge.py#L135) c11 | _self_check | iris/engine/diagram_tool_nudge.py:append_hint_to_last_tool_result |
| [iris/knowledge/_check_wiki_filing.py:78](../../../iris/knowledge/_check_wiki_filing.py#L78) c16 | check_hobby_without_folder_word | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/_check_wiki_filing.py:91](../../../iris/knowledge/_check_wiki_filing.py#L91) c16 | check_ambiguous_stays_inbox | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/_check_wiki_filing.py:112](../../../iris/knowledge/_check_wiki_filing.py#L112) c16 | check_study_field_then_neighbor | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/_check_wiki_filing.py:119](../../../iris/knowledge/_check_wiki_filing.py#L119) c16 | check_study_field_then_neighbor | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/_check_wiki_filing.py:130](../../../iris/knowledge/_check_wiki_filing.py#L130) c16 | check_model_place_without_embedder | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/_check_wiki_filing.py:136](../../../iris/knowledge/_check_wiki_filing.py#L136) c17 | check_model_place_without_embedder | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/_check_wiki_filing.py:150](../../../iris/knowledge/_check_wiki_filing.py#L150) c16 | check_open_project_folder | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/_check_wiki_filing.py:161](../../../iris/knowledge/_check_wiki_filing.py#L161) c16 | check_explicit_path | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/_check_wiki_filing.py:171](../../../iris/knowledge/_check_wiki_filing.py#L171) c8 | check_search_hides_secrets | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/_check_wiki_filing.py:172](../../../iris/knowledge/_check_wiki_filing.py#L172) c8 | check_search_hides_secrets | iris/knowledge/wiki_filing.py:file_user_note |
| [iris/knowledge/answer_grounding.py:146](../../../iris/knowledge/answer_grounding.py#L146) c11 | _check | iris/knowledge/answer_grounding.py:classify_turn |
| [iris/knowledge/answer_grounding.py:147](../../../iris/knowledge/answer_grounding.py#L147) c11 | _check | iris/knowledge/answer_grounding.py:classify_turn |
| [iris/knowledge/answer_grounding.py:148](../../../iris/knowledge/answer_grounding.py#L148) c11 | _check | iris/knowledge/answer_grounding.py:classify_turn |
| [iris/knowledge/answer_grounding.py:149](../../../iris/knowledge/answer_grounding.py#L149) c11 | _check | iris/knowledge/answer_grounding.py:classify_turn |
| [iris/knowledge/answer_grounding.py:150](../../../iris/knowledge/answer_grounding.py#L150) c11 | _check | iris/knowledge/answer_grounding.py:classify_turn |
| [iris/knowledge/answer_grounding.py:151](../../../iris/knowledge/answer_grounding.py#L151) c11 | _check | iris/knowledge/answer_grounding.py:classify_turn |
| [iris/knowledge/answer_grounding.py:152](../../../iris/knowledge/answer_grounding.py#L152) c11 | _check | iris/knowledge/answer_grounding.py:classify_turn |
| [iris/knowledge/answer_grounding.py:153](../../../iris/knowledge/answer_grounding.py#L153) c11 | _check | iris/knowledge/answer_grounding.py:classify_turn |
| [iris/knowledge/answer_grounding.py:154](../../../iris/knowledge/answer_grounding.py#L154) c11 | _check | iris/knowledge/answer_grounding.py:turn_has_grounding_material |
| [iris/knowledge/answer_grounding.py:155](../../../iris/knowledge/answer_grounding.py#L155) c15 | _check | iris/knowledge/answer_grounding.py:turn_has_grounding_material |
| [iris/knowledge/answer_grounding.py:156](../../../iris/knowledge/answer_grounding.py#L156) c11 | _check | iris/knowledge/answer_grounding.py:wants_wiki_lookup |
| [iris/knowledge/answer_grounding.py:157](../../../iris/knowledge/answer_grounding.py#L157) c15 | _check | iris/knowledge/answer_grounding.py:wants_wiki_lookup |
| [iris/knowledge/answer_grounding.py:158](../../../iris/knowledge/answer_grounding.py#L158) c15 | _check | iris/knowledge/answer_grounding.py:wants_wiki_lookup |
| [iris/knowledge/answer_grounding.py:159](../../../iris/knowledge/answer_grounding.py#L159) c11 | _check | iris/knowledge/answer_grounding.py:wants_iris_structure |
| [iris/knowledge/answer_grounding.py:160](../../../iris/knowledge/answer_grounding.py#L160) c11 | _check | iris/knowledge/answer_grounding.py:wants_iris_structure |
| [iris/knowledge/answer_grounding.py:161](../../../iris/knowledge/answer_grounding.py#L161) c11 | _check | iris/knowledge/answer_grounding.py:wants_iris_structure |
| [iris/knowledge/answer_grounding.py:162](../../../iris/knowledge/answer_grounding.py#L162) c15 | _check | iris/knowledge/answer_grounding.py:wants_iris_structure |
| [iris/knowledge/answer_grounding.py:163](../../../iris/knowledge/answer_grounding.py#L163) c15 | _check | iris/knowledge/answer_grounding.py:wants_iris_structure |
| [iris/knowledge/answer_grounding.py:164](../../../iris/knowledge/answer_grounding.py#L164) c15 | _check | iris/knowledge/answer_grounding.py:wants_iris_structure |
| [iris/knowledge/answer_grounding.py:167](../../../iris/knowledge/answer_grounding.py#L167) c12 | _check | iris/knowledge/answer_grounding.py:settle_grounded_answer |
| [iris/knowledge/answer_grounding.py:180](../../../iris/knowledge/answer_grounding.py#L180) c12 | _check | iris/knowledge/answer_grounding.py:settle_grounded_answer |
| [iris/knowledge/answer_grounding.py:193](../../../iris/knowledge/answer_grounding.py#L193) c14 | _check | iris/knowledge/answer_grounding.py:settle_grounded_answer |
| [iris/knowledge/answer_grounding.py:213](../../../iris/knowledge/answer_grounding.py#L213) c19 | _check | iris/knowledge/answer_grounding.py:material_from_history |
| [iris/knowledge/wiki_claim.py:45](../../../iris/knowledge/wiki_claim.py#L45) c11 | _check | iris/knowledge/wiki_claim.py:settle_wiki_claim |
| [iris/knowledge/wiki_claim.py:46](../../../iris/knowledge/wiki_claim.py#L46) c11 | _check | iris/knowledge/wiki_claim.py:settle_wiki_claim |
| [iris/knowledge/wiki_claim.py:48](../../../iris/knowledge/wiki_claim.py#L48) c11 | _check | iris/knowledge/wiki_claim.py:settle_wiki_claim |
| [iris/knowledge/wiki_claim.py:50](../../../iris/knowledge/wiki_claim.py#L50) c11 | _check | iris/knowledge/wiki_claim.py:settle_wiki_claim |
| [iris/knowledge/wiki_claim.py:51](../../../iris/knowledge/wiki_claim.py#L51) c11 | _check | iris/knowledge/wiki_claim.py:settle_wiki_claim |
| [iris/knowledge/wiki_claim.py:52](../../../iris/knowledge/wiki_claim.py#L52) c15 | _check | iris/knowledge/wiki_claim.py:wiki_work_goal |
| [iris/knowledge/wiki_claim.py:54](../../../iris/knowledge/wiki_claim.py#L54) c11 | _check | iris/knowledge/wiki_claim.py:relocate_goal |
| [iris/knowledge/wiki_claim.py:56](../../../iris/knowledge/wiki_claim.py#L56) c11 | _check | iris/knowledge/wiki_claim.py:settle_wiki_claim |
| [iris/knowledge/wiki_claim.py:57](../../../iris/knowledge/wiki_claim.py#L57) c43 | _check | iris/knowledge/wiki_claim.py:settle_wiki_claim |
| [iris/knowledge/wiki_claim.py:58](../../../iris/knowledge/wiki_claim.py#L58) c15 | _check | iris/knowledge/wiki_claim.py:relocate_goal |
| [iris/knowledge/wiki_command.py:242](../../../iris/knowledge/wiki_command.py#L242) c11 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:246](../../../iris/knowledge/wiki_command.py#L246) c11 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:250](../../../iris/knowledge/wiki_command.py#L250) c11 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:254](../../../iris/knowledge/wiki_command.py#L254) c13 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:262](../../../iris/knowledge/wiki_command.py#L262) c11 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:265](../../../iris/knowledge/wiki_command.py#L265) c13 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:267](../../../iris/knowledge/wiki_command.py#L267) c11 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:268](../../../iris/knowledge/wiki_command.py#L268) c11 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:270](../../../iris/knowledge/wiki_command.py#L270) c11 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:271](../../../iris/knowledge/wiki_command.py#L271) c11 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:273](../../../iris/knowledge/wiki_command.py#L273) c14 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:275](../../../iris/knowledge/wiki_command.py#L275) c11 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:277](../../../iris/knowledge/wiki_command.py#L277) c14 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:281](../../../iris/knowledge/wiki_command.py#L281) c14 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/knowledge/wiki_command.py:284](../../../iris/knowledge/wiki_command.py#L284) c13 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [iris/runtime/_check_tool_force.py:23](../../../iris/runtime/_check_tool_force.py#L23) c13 | main | iris/system/iris_agent_tool_choice.py:iris_tool_force_policy |
| [iris/runtime/_check_tool_force.py:86](../../../iris/runtime/_check_tool_force.py#L86) c13 | main | iris/runtime/tool_force.py:unwrap_respond_payload |
| [iris/runtime/_check_tool_force.py:89](../../../iris/runtime/_check_tool_force.py#L89) c11 | main | iris/runtime/tool_force.py:side_effect_goal |
| [iris/runtime/_check_tool_force.py:90](../../../iris/runtime/_check_tool_force.py#L90) c11 | main | iris/runtime/tool_force.py:side_effect_goal |
| [iris/runtime/_check_tool_force.py:91](../../../iris/runtime/_check_tool_force.py#L91) c15 | main | iris/runtime/tool_force.py:side_effect_goal |
| [iris/runtime/_check_tool_force.py:93](../../../iris/runtime/_check_tool_force.py#L93) c15 | main | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/runtime/_check_tool_force.py:94](../../../iris/runtime/_check_tool_force.py#L94) c11 | main | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/runtime/_check_tool_force.py:99](../../../iris/runtime/_check_tool_force.py#L99) c11 | main | iris/runtime/tool_force.py:honesty_rejects_side_effect_success |
| [iris/runtime/_check_tool_force.py:104](../../../iris/runtime/_check_tool_force.py#L104) c15 | main | iris/runtime/turn_verify.py:verify_file_create_turn |
| [iris/runtime/_check_turn_verify.py:34](../../../iris/runtime/_check_turn_verify.py#L34) c11 | _check | iris/runtime/turn_verify.py:verify_file_create_turn |
| [iris/runtime/_check_turn_verify.py:48](../../../iris/runtime/_check_turn_verify.py#L48) c20 | _check | iris/runtime/turn_verify.py:verify_file_create_turn |
| [iris/runtime/_check_turn_verify.py:61](../../../iris/runtime/_check_turn_verify.py#L61) c17 | _check | iris/runtime/turn_verify.py:verify_file_create_turn |
| [iris/runtime/_check_turn_verify.py:72](../../../iris/runtime/_check_turn_verify.py#L72) c21 | _check | iris/runtime/turn_verify.py:verify_file_create_turn |
| [iris/runtime/_check_turn_verify.py:84](../../../iris/runtime/_check_turn_verify.py#L84) c14 | _check | iris/runtime/turn_verify.py:verify_file_create_turn |
| [iris/runtime/_check_turn_verify.py:98](../../../iris/runtime/_check_turn_verify.py#L98) c16 | _check | iris/runtime/turn_verify.py:verify_file_create_turn |
| [iris/runtime/_check_turn_verify.py:111](../../../iris/runtime/_check_turn_verify.py#L111) c15 | _check | iris/runtime/turn_verify.py:verify_file_create_turn |
| [iris/runtime/_check_turn_verify.py:123](../../../iris/runtime/_check_turn_verify.py#L123) c14 | _check | iris/runtime/turn_verify.py:verify_file_create_turn |
| [iris/runtime/turn_followthrough.py:153](../../../iris/runtime/turn_followthrough.py#L153) c8 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:155](../../../iris/runtime/turn_followthrough.py#L155) c11 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:156](../../../iris/runtime/turn_followthrough.py#L156) c11 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:157](../../../iris/runtime/turn_followthrough.py#L157) c11 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:159](../../../iris/runtime/turn_followthrough.py#L159) c8 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:161](../../../iris/runtime/turn_followthrough.py#L161) c11 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:163](../../../iris/runtime/turn_followthrough.py#L163) c8 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:172](../../../iris/runtime/turn_followthrough.py#L172) c8 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:174](../../../iris/runtime/turn_followthrough.py#L174) c11 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:176](../../../iris/runtime/turn_followthrough.py#L176) c11 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:177](../../../iris/runtime/turn_followthrough.py#L177) c11 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:179](../../../iris/runtime/turn_followthrough.py#L179) c8 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:183](../../../iris/runtime/turn_followthrough.py#L183) c8 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:194](../../../iris/runtime/turn_followthrough.py#L194) c11 | _check | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/runtime/turn_followthrough.py:195](../../../iris/runtime/turn_followthrough.py#L195) c15 | _check | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/runtime/turn_followthrough.py:196](../../../iris/runtime/turn_followthrough.py#L196) c11 | _check | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/runtime/turn_followthrough.py:197](../../../iris/runtime/turn_followthrough.py#L197) c11 | _check | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/runtime/turn_followthrough.py:198](../../../iris/runtime/turn_followthrough.py#L198) c11 | _check | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/runtime/turn_followthrough.py:199](../../../iris/runtime/turn_followthrough.py#L199) c15 | _check | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/runtime/turn_followthrough.py:200](../../../iris/runtime/turn_followthrough.py#L200) c15 | _check | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/runtime/turn_followthrough.py:201](../../../iris/runtime/turn_followthrough.py#L201) c15 | _check | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/runtime/turn_followthrough.py:202](../../../iris/runtime/turn_followthrough.py#L202) c15 | _check | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/runtime/turn_followthrough.py:204](../../../iris/runtime/turn_followthrough.py#L204) c8 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:213](../../../iris/runtime/turn_followthrough.py#L213) c8 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:221](../../../iris/runtime/turn_followthrough.py#L221) c11 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:223](../../../iris/runtime/turn_followthrough.py#L223) c8 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:232](../../../iris/runtime/turn_followthrough.py#L232) c8 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/runtime/turn_followthrough.py:241](../../../iris/runtime/turn_followthrough.py#L241) c8 | _check | iris/runtime/turn_followthrough.py:decide_followthrough |
| [iris/system/_check_browser_hermes_play.py:36](../../../iris/system/_check_browser_hermes_play.py#L36) c11 | _home_messages | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [iris/system/_check_build_run_shell.py:16](../../../iris/system/_check_build_run_shell.py#L16) c11 | main | iris/system/project_ops.py:plan_run |
| [iris/system/_check_build_run_shell.py:29](../../../iris/system/_check_build_run_shell.py#L29) c8 | main | iris/system/project_ops.py:build_run_command |
| [iris/system/_check_build_run_shell.py:34](../../../iris/system/_check_build_run_shell.py#L34) c16 | main | iris/system/project_ops.py:plan_run |
| [iris/system/_check_build_run_shell.py:43](../../../iris/system/_check_build_run_shell.py#L43) c16 | main | iris/system/project_ops.py:build_run_command |
| [iris/system/_check_execution_policy.py:105](../../../iris/system/_check_execution_policy.py#L105) c12 | _check_path_denied_outside_root | iris/system/project_ops.py:resolve_under_root |
| [iris/system/_check_execution_policy.py:110](../../../iris/system/_check_execution_policy.py#L110) c28 | _check_path_denied_outside_root | iris/system/project_ops.py:resolve_under_root |
| [iris/system/_check_github_extension_install.py:107](../../../iris/system/_check_github_extension_install.py#L107) c10 | _check_parse | iris/system/github_extension_install.py:parse_extension_request |
| [iris/system/_check_github_extension_install.py:109](../../../iris/system/_check_github_extension_install.py#L109) c12 | _check_parse | iris/system/github_extension_install.py:parse_extension_request |
| [iris/system/_check_github_extension_install.py:111](../../../iris/system/_check_github_extension_install.py#L111) c11 | _check_parse | iris/system/github_extension_install.py:parse_extension_request |
| [iris/system/_check_github_extension_install.py:115](../../../iris/system/_check_github_extension_install.py#L115) c11 | _check_parse | iris/system/github_extension_install.py:parse_extension_request |
| [iris/system/_check_github_extension_install.py:338](../../../iris/system/_check_github_extension_install.py#L338) c16 | _check_live | iris/system/github_extension_install.py:_mcp_specs |
| [iris/system/_check_product_no_iris_control_mcp.py:37](../../../iris/system/_check_product_no_iris_control_mcp.py#L37) c12 | _assert_memory_nudge_speak_tools_product | iris/system/iris_agent_memory_nudge.py:_nudge_block |
| [iris/system/_check_product_no_iris_control_mcp.py:89](../../../iris/system/_check_product_no_iris_control_mcp.py#L89) c14 | _assert_memory_nudge_speak_tools_product | iris/system/iris_agent_memory_nudge.py:ensure_memory_nudge |
| [iris/system/_check_project_delete.py:38](../../../iris/system/_check_project_delete.py#L38) c11 | check_ops_delete | iris/system/project_ops.py:dangerous_delete_reason |
| [iris/system/_check_project_delete.py:39](../../../iris/system/_check_project_delete.py#L39) c11 | check_ops_delete | iris/system/project_ops.py:dangerous_delete_reason |
| [iris/system/_check_workspace_environment.py:123](../../../iris/system/_check_workspace_environment.py#L123) c15 | _check_plan_run_py_no_create | iris/system/project_ops.py:plan_run |
| [iris/system/_check_workspace_environment.py:126](../../../iris/system/_check_workspace_environment.py#L126) c15 | _check_plan_run_py_no_create | iris/system/project_ops.py:build_run_command |
| [iris/ui/_check_agent_turn_tools.py:28](../../../iris/ui/_check_agent_turn_tools.py#L28) c11 | main | iris/runtime/agent_local_gate.py:iris_agent_owns_local_intents |
| [iris/ui/_check_agent_turn_tools.py:29](../../../iris/ui/_check_agent_turn_tools.py#L29) c11 | main | iris/runtime/agent_local_gate.py:iris_agent_owns_local_intents |
| [iris/ui/_check_agent_turn_tools.py:88](../../../iris/ui/_check_agent_turn_tools.py#L88) c15 | main | iris/knowledge/pdf_export.py:verify_pdf_file |
| [iris/ui/_check_chip_pdf_enrich.py:137](../../../iris/ui/_check_chip_pdf_enrich.py#L137) c12 | _check_d_query_terms_lab_id | iris/runtime/attachment_context.py:query_terms |
| [iris/ui/_check_file_write_claim.py:101](../../../iris/ui/_check_file_write_claim.py#L101) c31 | CompletionGateTests.test_ok_file_present_includes_path | iris/ui/chat/file_write_claim.py:verified_write_path |
| [iris/ui/_check_file_write_claim.py:104](../../../iris/ui/_check_file_write_claim.py#L104) c19 | CompletionGateTests.test_ok_file_present_includes_path | iris/ui/chat/file_write_claim.py:settle_completion_claim |
| [iris/ui/_check_file_write_claim.py:112](../../../iris/ui/_check_file_write_claim.py#L112) c31 | CompletionGateTests.test_ok_without_file_is_not_success | iris/ui/chat/file_write_claim.py:verified_write_path |
| [iris/ui/_check_file_write_claim.py:119](../../../iris/ui/_check_file_write_claim.py#L119) c15 | CompletionGateTests.test_claim_without_tool_is_not_success | iris/ui/chat/file_write_claim.py:settle_completion_claim |
| [iris/ui/_check_file_write_claim.py:126](../../../iris/ui/_check_file_write_claim.py#L126) c15 | CompletionGateTests.test_soft_claim_without_tool_is_chat_only | iris/ui/chat/file_write_claim.py:settle_completion_claim |
| [iris/ui/_check_file_write_claim.py:130](../../../iris/ui/_check_file_write_claim.py#L130) c19 | CompletionGateTests.test_soft_claim_without_tool_is_chat_only | iris/ui/chat/file_write_claim.py:settle_completion_claim |
| [iris/ui/_check_file_write_claim.py:145](../../../iris/ui/_check_file_write_claim.py#L145) c19 | CompletionGateTests.test_claim_with_fence_writes_once | iris/ui/chat/file_write_claim.py:settle_completion_claim |
| [iris/ui/_check_file_write_claim.py:152](../../../iris/ui/_check_file_write_claim.py#L152) c24 | CompletionGateTests.test_local_write_plan_pairs_named_fence | iris/ui/chat/file_write_claim.py:file_create_goal |
| [iris/ui/_check_file_write_claim.py:153](../../../iris/ui/_check_file_write_claim.py#L153) c25 | CompletionGateTests.test_local_write_plan_pairs_named_fence | iris/ui/chat/file_write_claim.py:file_create_goal |
| [iris/ui/_check_file_write_claim.py:154](../../../iris/ui/_check_file_write_claim.py#L154) c16 | CompletionGateTests.test_local_write_plan_pairs_named_fence | iris/ui/chat/file_write_claim.py:plan_local_file_writes |
| [iris/ui/_check_file_write_claim.py:160](../../../iris/ui/_check_file_write_claim.py#L160) c14 | CompletionGateTests.test_local_write_plan_pairs_named_fence | iris/ui/chat/file_write_claim.py:plan_local_file_writes |
| [iris/ui/_check_file_write_claim.py:167](../../../iris/ui/_check_file_write_claim.py#L167) c15 | CompletionGateTests.test_local_write_plan_pairs_named_fence | iris/ui/chat/file_write_claim.py:plan_local_file_writes |
| [iris/ui/_check_file_write_claim.py:169](../../../iris/ui/_check_file_write_claim.py#L169) c20 | CompletionGateTests.test_local_write_plan_pairs_named_fence | iris/ui/chat/file_write_claim.py:plan_local_file_writes |
| [iris/ui/_check_file_write_claim.py:174](../../../iris/ui/_check_file_write_claim.py#L174) c25 | CompletionGateTests.test_local_write_plan_pairs_named_fence | iris/ui/chat/file_write_claim.py:plan_local_file_writes |
| [iris/ui/_check_file_write_claim.py:189](../../../iris/ui/_check_file_write_claim.py#L189) c16 | CompletionGateTests.test_content_match_readback_gates_evidence | iris/ui/chat/file_write_claim.py:verified_write_path |
| [iris/ui/_check_file_write_claim.py:193](../../../iris/ui/_check_file_write_claim.py#L193) c16 | CompletionGateTests.test_content_match_readback_gates_evidence | iris/ui/chat/file_write_claim.py:turn_write_evidence |
| [iris/ui/_check_file_write_claim.py:204](../../../iris/ui/_check_file_write_claim.py#L204) c29 | CompletionGateTests.test_content_match_readback_gates_evidence | iris/ui/chat/file_write_claim.py:verified_write_path |
| [iris/ui/_check_file_write_claim.py:206](../../../iris/ui/_check_file_write_claim.py#L206) c16 | CompletionGateTests.test_content_match_readback_gates_evidence | iris/ui/chat/file_write_claim.py:turn_write_evidence |
| [iris/ui/_check_file_write_claim.py:212](../../../iris/ui/_check_file_write_claim.py#L212) c19 | CompletionGateTests.test_content_match_readback_gates_evidence | iris/ui/chat/file_write_claim.py:settle_completion_claim |
| [iris/ui/_check_file_write_claim.py:237](../../../iris/ui/_check_file_write_claim.py#L237) c29 | CompletionGateTests.test_open_fail_on_disk_is_not_chat_only_missing | iris/ui/chat/file_write_claim.py:verified_write_path |
| [iris/ui/_check_file_write_claim.py:238](../../../iris/ui/_check_file_write_claim.py#L238) c19 | CompletionGateTests.test_open_fail_on_disk_is_not_chat_only_missing | iris/ui/chat/file_write_claim.py:settle_completion_claim |
| [iris/ui/_check_file_write_claim.py:240](../../../iris/ui/_check_file_write_claim.py#L240) c30 | CompletionGateTests.test_open_fail_on_disk_is_not_chat_only_missing | iris/ui/chat/file_write_claim.py:verified_write_path |
| [iris/ui/_check_file_write_claim.py:255](../../../iris/ui/_check_file_write_claim.py#L255) c29 | CompletionGateTests.test_open_fail_on_disk_is_not_chat_only_missing | iris/ui/chat/file_write_claim.py:verified_write_path |
| [iris/ui/_check_file_write_claim.py:272](../../../iris/ui/_check_file_write_claim.py#L272) c18 | ImagePipeTests.test_writes_open_file_only | iris/ui/chat/file_write_claim.py:apply_image_code_pipe |
| [iris/ui/_check_file_write_claim.py:301](../../../iris/ui/_check_file_write_claim.py#L301) c22 | ImagePipeTests.test_missing_at_and_no_editor_do_not_write | iris/ui/chat/file_write_claim.py:apply_image_code_pipe |
| [iris/ui/_check_file_write_claim.py:318](../../../iris/ui/_check_file_write_claim.py#L318) c24 | ImagePipeTests.test_missing_at_and_no_editor_do_not_write | iris/ui/chat/file_write_claim.py:apply_image_code_pipe |
| [iris/ui/_check_file_write_claim.py:333](../../../iris/ui/_check_file_write_claim.py#L333) c19 | ImagePipeTests.test_missing_at_and_no_editor_do_not_write | iris/ui/chat/file_write_claim.py:apply_image_code_pipe |
| [iris/ui/_check_file_write_claim.py:346](../../../iris/ui/_check_file_write_claim.py#L346) c20 | ImagePipeTests.test_missing_at_and_no_editor_do_not_write | iris/ui/chat/file_write_claim.py:apply_image_code_pipe |
| [iris/ui/_check_ide_request_tools.py:39](../../../iris/ui/_check_ide_request_tools.py#L39) c14 | check_pdf | iris/ui/chat/file_write_claim.py:settle_completion_claim |
| [iris/ui/_check_ide_request_tools.py:45](../../../iris/ui/_check_ide_request_tools.py#L45) c15 | check_pdf | iris/ui/chat/file_write_claim.py:settle_completion_claim |
| [iris/ui/_check_ide_scenarios_v2.py:101](../../../iris/ui/_check_ide_scenarios_v2.py#L101) c11 | main | iris/system/project_ops.py:find_similar_projects |
| [iris/ui/_check_material_excerpt.py:61](../../../iris/ui/_check_material_excerpt.py#L61) c11 | main | iris/knowledge/material_excerpt.py:turn_should_read_materials |
| [iris/ui/_check_material_excerpt.py:72](../../../iris/ui/_check_material_excerpt.py#L72) c16 | main | iris/knowledge/material_excerpt.py:build_material_block |
| [iris/ui/_check_material_excerpt.py:76](../../../iris/ui/_check_material_excerpt.py#L76) c19 | main | iris/knowledge/material_excerpt.py:build_material_block |
| [iris/ui/_check_material_excerpt.py:80](../../../iris/ui/_check_material_excerpt.py#L80) c15 | main | iris/knowledge/material_excerpt.py:build_material_block |
| [iris/ui/_check_material_excerpt.py:90](../../../iris/ui/_check_material_excerpt.py#L90) c23 | main | iris/knowledge/material_excerpt.py:build_material_block |
| [iris/ui/_check_material_excerpt.py:97](../../../iris/ui/_check_material_excerpt.py#L97) c36 | main | iris/knowledge/material_excerpt.py:build_material_block |
| [iris/ui/_check_material_excerpt.py:101](../../../iris/ui/_check_material_excerpt.py#L101) c36 | main | iris/knowledge/material_excerpt.py:build_material_block |
| [iris/ui/_check_material_excerpt.py:105](../../../iris/ui/_check_material_excerpt.py#L105) c32 | main | iris/knowledge/material_excerpt.py:build_material_block |
| [iris/ui/_check_material_excerpt.py:109](../../../iris/ui/_check_material_excerpt.py#L109) c21 | main | iris/knowledge/material_excerpt.py:build_material_block |
| [iris/ui/_check_material_excerpt.py:118](../../../iris/ui/_check_material_excerpt.py#L118) c24 | main | iris/knowledge/material_excerpt.py:build_material_block |
| [iris/ui/_check_no_toolcalls_gate.py:44](../../../iris/ui/_check_no_toolcalls_gate.py#L44) c11 | check_turn_notice_tool_intent | iris/ui/chat/no_toolcalls_gate.py:tool_intent_utterance |
| [iris/ui/_check_no_toolcalls_gate.py:45](../../../iris/ui/_check_no_toolcalls_gate.py#L45) c11 | check_turn_notice_tool_intent | iris/ui/chat/no_toolcalls_gate.py:tool_intent_utterance |
| [iris/ui/_check_no_toolcalls_gate.py:46](../../../iris/ui/_check_no_toolcalls_gate.py#L46) c11 | check_turn_notice_tool_intent | iris/ui/chat/no_toolcalls_gate.py:tool_intent_utterance |
| [iris/ui/_check_no_toolcalls_gate.py:47](../../../iris/ui/_check_no_toolcalls_gate.py#L47) c11 | check_turn_notice_tool_intent | iris/ui/chat/no_toolcalls_gate.py:tool_intent_utterance |
| [iris/ui/_check_no_toolcalls_gate.py:48](../../../iris/ui/_check_no_toolcalls_gate.py#L48) c15 | check_turn_notice_tool_intent | iris/ui/chat/no_toolcalls_gate.py:tool_intent_utterance |
| [iris/ui/_check_no_toolcalls_gate.py:50](../../../iris/ui/_check_no_toolcalls_gate.py#L50) c12 | check_turn_notice_tool_intent | iris/ui/chat/no_toolcalls_gate.py:turn_notice |
| [iris/ui/_check_no_toolcalls_gate.py:59](../../../iris/ui/_check_no_toolcalls_gate.py#L59) c8 | check_turn_notice_tool_intent | iris/ui/chat/no_toolcalls_gate.py:turn_notice |
| [iris/ui/_check_no_toolcalls_gate.py:68](../../../iris/ui/_check_no_toolcalls_gate.py#L68) c8 | check_turn_notice_tool_intent | iris/ui/chat/no_toolcalls_gate.py:turn_notice |
| [iris/ui/_check_no_toolcalls_gate.py:77](../../../iris/ui/_check_no_toolcalls_gate.py#L77) c8 | check_turn_notice_tool_intent | iris/ui/chat/no_toolcalls_gate.py:turn_notice |
| [iris/ui/_check_no_toolcalls_gate.py:87](../../../iris/ui/_check_no_toolcalls_gate.py#L87) c8 | check_turn_notice_tool_intent | iris/ui/chat/no_toolcalls_gate.py:turn_notice |
| [iris/ui/_check_no_toolcalls_gate.py:102](../../../iris/ui/_check_no_toolcalls_gate.py#L102) c11 | check_wiki_grounding_passthrough | iris/ui/chat/file_write_claim.py:settle_completion_claim |
| [iris/ui/_check_pdf_export.py:25](../../../iris/ui/_check_pdf_export.py#L25) c11 | main | iris/knowledge/pdf_export.py:is_pdf_save_intent |
| [iris/ui/_check_pdf_export.py:26](../../../iris/ui/_check_pdf_export.py#L26) c11 | main | iris/knowledge/pdf_export.py:is_pdf_save_intent |
| [iris/ui/_check_pdf_export.py:27](../../../iris/ui/_check_pdf_export.py#L27) c15 | main | iris/knowledge/pdf_export.py:is_pdf_save_intent |
| [iris/ui/_check_pdf_export.py:28](../../../iris/ui/_check_pdf_export.py#L28) c11 | main | iris/knowledge/pdf_export.py:output_path_for |
| [iris/ui/_check_pdf_export.py:33](../../../iris/ui/_check_pdf_export.py#L33) c14 | main | iris/knowledge/pdf_export.py:save_pdf |
| [iris/ui/_check_pdf_export.py:38](../../../iris/ui/_check_pdf_export.py#L38) c14 | main | iris/knowledge/pdf_export.py:save_pdf |
| [iris/ui/_check_pdf_export.py:43](../../../iris/ui/_check_pdf_export.py#L43) c14 | main | iris/knowledge/pdf_export.py:save_pdf |
| [iris/ui/_check_pdf_export.py:47](../../../iris/ui/_check_pdf_export.py#L47) c16 | main | iris/knowledge/pdf_export.py:save_pdf |
| [iris/ui/_check_pdf_export.py:52](../../../iris/ui/_check_pdf_export.py#L52) c14 | main | iris/knowledge/pdf_export.py:save_pdf |
| [iris/ui/_check_pdf_export.py:56](../../../iris/ui/_check_pdf_export.py#L56) c18 | main | iris/knowledge/pdf_export.py:save_pdf |
| [iris/ui/_check_pdf_export.py:60](../../../iris/ui/_check_pdf_export.py#L60) c14 | main | iris/knowledge/pdf_export.py:save_pdf |
| [iris/ui/_check_pdf_export.py:65](../../../iris/ui/_check_pdf_export.py#L65) c14 | main | iris/knowledge/pdf_export.py:save_pdf |
| [iris/ui/_check_pdf_export.py:71](../../../iris/ui/_check_pdf_export.py#L71) c14 | main | iris/knowledge/pdf_export.py:save_pdf |
| [iris/ui/_check_pdf_export.py:75](../../../iris/ui/_check_pdf_export.py#L75) c18 | main | iris/knowledge/pdf_export.py:save_pdf |
| [iris/ui/_check_pdf_export.py:79](../../../iris/ui/_check_pdf_export.py#L79) c16 | main | iris/knowledge/pdf_export.py:save_pdf |
| [iris/ui/_check_project_python.py:24](../../../iris/ui/_check_project_python.py#L24) c15 | main | iris/system/project_ops.py:build_run_command |
| [iris/ui/_check_terminal_force.py:12](../../../iris/ui/_check_terminal_force.py#L12) c15 | check_hermes_terminal_not_tool_ok | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/ui/_check_terminal_force.py:13](../../../iris/ui/_check_terminal_force.py#L13) c15 | check_hermes_terminal_not_tool_ok | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/ui/_check_terminal_force.py:14](../../../iris/ui/_check_terminal_force.py#L14) c15 | check_hermes_terminal_not_tool_ok | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/ui/_check_terminal_force.py:15](../../../iris/ui/_check_terminal_force.py#L15) c11 | check_hermes_terminal_not_tool_ok | iris/runtime/turn_followthrough.py:counts_as_tool_ok |
| [iris/ui/_check_vibe_reveal.py:39](../../../iris/ui/_check_vibe_reveal.py#L39) c15 | main | iris/system/project_ops.py:build_run_command |
| [iris/ui/_check_wiki_save_intent.py:16](../../../iris/ui/_check_wiki_save_intent.py#L16) c11 | main | iris/knowledge/wiki_save_intent.py:is_wiki_save_intent |
| [iris/ui/_check_wiki_save_intent.py:17](../../../iris/ui/_check_wiki_save_intent.py#L17) c11 | main | iris/knowledge/wiki_save_intent.py:wants_summarize |
| [iris/ui/_check_wiki_save_intent.py:18](../../../iris/ui/_check_wiki_save_intent.py#L18) c15 | main | iris/knowledge/wiki_save_intent.py:wants_summarize |
| [iris/ui/_check_wiki_save_intent.py:23](../../../iris/ui/_check_wiki_save_intent.py#L23) c14 | main | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [iris/ui/_check_wiki_save_intent.py:31](../../../iris/ui/_check_wiki_save_intent.py#L31) c11 | main | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [iris/ui/wiki_turn.py:241](../../../iris/ui/wiki_turn.py#L241) c11 | _check | iris/ui/wiki_turn.py:wiki_requests_go_to_hermes |
| [iris/ui/wiki_turn.py:242](../../../iris/ui/wiki_turn.py#L242) c11 | _check | iris/ui/wiki_turn.py:local_document_wiki_save_enabled |
| [iris/ui/wiki_turn.py:243](../../../iris/ui/wiki_turn.py#L243) c13 | _check | iris/knowledge/wiki_command.py:parse_wiki_command |
| [tests/browser/test_browser_agent.py:34](../../../tests/browser/test_browser_agent.py#L34) c25 | ClassifyBrowseTests.test_news_is_browse_not_today | iris/knowledge/answer_grounding.py:classify_turn |
| [tests/browser/test_browser_agent.py:35](../../../tests/browser/test_browser_agent.py#L35) c25 | ClassifyBrowseTests.test_news_is_browse_not_today | iris/knowledge/answer_grounding.py:classify_turn |
| [tests/browser/test_browser_agent.py:36](../../../tests/browser/test_browser_agent.py#L36) c25 | ClassifyBrowseTests.test_news_is_browse_not_today | iris/knowledge/answer_grounding.py:classify_turn |
| [tests/browser/test_browser_agent.py:37](../../../tests/browser/test_browser_agent.py#L37) c25 | ClassifyBrowseTests.test_news_is_browse_not_today | iris/knowledge/answer_grounding.py:classify_turn |
| [tests/browser/test_browser_agent.py:40](../../../tests/browser/test_browser_agent.py#L40) c25 | ClassifyBrowseTests.test_weather_stays_today | iris/knowledge/answer_grounding.py:classify_turn |
| [tests/browser/test_browser_agent.py:41](../../../tests/browser/test_browser_agent.py#L41) c25 | ClassifyBrowseTests.test_weather_stays_today | iris/knowledge/answer_grounding.py:classify_turn |
| [tests/browser/test_browser_agent.py:44](../../../tests/browser/test_browser_agent.py#L44) c25 | ClassifyBrowseTests.test_browse_does_not_set_search_today | iris/knowledge/answer_grounding.py:classify_turn |
| [tests/browser/test_browser_agent.py:45](../../../tests/browser/test_browser_agent.py#L45) c24 | ClassifyBrowseTests.test_browse_does_not_set_search_today | iris/knowledge/answer_grounding.py:classify_turn |
| [tests/browser/test_browser_intent.py:48](../../../tests/browser/test_browser_intent.py#L48) c11 | _home_screen_payload | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [tests/browser/test_browser_intent.py:64](../../../tests/browser/test_browser_intent.py#L64) c22 | BrowserIntentTests.test_gate_stays_a_bool | iris/runtime/agent_local_gate.py:iris_agent_owns_local_intents |
| [tests/browser/test_browser_intent.py:65](../../../tests/browser/test_browser_intent.py#L65) c22 | BrowserIntentTests.test_gate_stays_a_bool | iris/runtime/agent_local_gate.py:iris_agent_owns_local_intents |
| [tests/test_call_voice.py:68](../../../tests/test_call_voice.py#L68) c24 | IntentMatchTests.test_answers_call_on_plain_phrase | iris/runtime/voice_intents.py:match_intent |
| [tests/test_call_voice.py:77](../../../tests/test_call_voice.py#L77) c24 | IntentMatchTests.test_tolerates_slurred_pronunciation | iris/runtime/voice_intents.py:match_intent |
| [tests/test_call_voice.py:83](../../../tests/test_call_voice.py#L83) c16 | IntentMatchTests.test_leading_filler_and_wake_word_ignored | iris/runtime/voice_intents.py:match_intent |
| [tests/test_call_voice.py:91](../../../tests/test_call_voice.py#L91) c24 | IntentMatchTests.test_negation_flips_to_reject | iris/runtime/voice_intents.py:match_intent |
| [tests/test_call_voice.py:100](../../../tests/test_call_voice.py#L100) c34 | IntentMatchTests.test_context_gates_call_intents | iris/runtime/voice_intents.py:match_intent |
| [tests/test_call_voice.py:105](../../../tests/test_call_voice.py#L105) c24 | IntentMatchTests.test_no_destructive_false_positives | iris/runtime/voice_intents.py:match_intent |
| [tests/test_call_voice.py:116](../../../tests/test_call_voice.py#L116) c34 | IntentMatchTests.test_idle_never_intercepts_normal_speech | iris/runtime/voice_intents.py:match_intent |
| [tests/test_call_voice.py:119](../../../tests/test_call_voice.py#L119) c26 | IntentMatchTests.test_hang_up_only_during_call | iris/runtime/voice_intents.py:match_intent |
| [tests/test_call_voice.py:120](../../../tests/test_call_voice.py#L120) c16 | IntentMatchTests.test_hang_up_only_during_call | iris/runtime/voice_intents.py:match_intent |
| [tests/test_call_voice.py:126](../../../tests/test_call_voice.py#L126) c26 | IntentMatchTests.test_alert_intents_need_a_pending_alert | iris/runtime/voice_intents.py:match_intent |
| [tests/test_call_voice.py:127](../../../tests/test_call_voice.py#L127) c16 | IntentMatchTests.test_alert_intents_need_a_pending_alert | iris/runtime/voice_intents.py:match_intent |
| [tests/test_call_voice.py:135](../../../tests/test_call_voice.py#L135) c34 | IntentMatchTests.test_empty_and_noise | iris/runtime/voice_intents.py:match_intent |
| [tests/test_call_voice.py:138](../../../tests/test_call_voice.py#L138) c25 | IntentMatchTests.test_normalize_strips_wake_word_and_spacing | iris/runtime/voice_intents.py:normalize |
| [tests/test_call_voice.py:147](../../../tests/test_call_voice.py#L147) c42 | IntentContextExposureTests.test_prompts_track_context | iris/runtime/voice_intents.py:prompts_for |
| [tests/test_call_voice.py:148](../../../tests/test_call_voice.py#L148) c45 | IntentContextExposureTests.test_prompts_track_context | iris/runtime/voice_intents.py:prompts_for |
| [tests/test_call_voice.py:149](../../../tests/test_call_voice.py#L149) c25 | IntentContextExposureTests.test_prompts_track_context | iris/runtime/voice_intents.py:prompts_for |
| [tests/test_call_voice.py:153](../../../tests/test_call_voice.py#L153) c33 | IntentContextExposureTests.test_allowed_intents_match_prompts | iris/runtime/voice_intents.py:allowed_intents |
| [tests/test_call_voice.py:153](../../../tests/test_call_voice.py#L153) c64 | IntentContextExposureTests.test_allowed_intents_match_prompts | iris/runtime/voice_intents.py:prompts_for |
| [tests/test_context_optimization.py:28](../../../tests/test_context_optimization.py#L28) c11 | test_retirement_preserves_requirements_decisions_and_retrievable_source | iris/runtime/chat_context.py:compact |
| [tests/test_context_optimization.py:69](../../../tests/test_context_optimization.py#L69) c15 | test_no_safe_reduction_keeps_every_requirement_and_reports_block | iris/runtime/chat_context.py:compact |
| [tests/test_context_optimization.py:126](../../../tests/test_context_optimization.py#L126) c12 | test_task_state_keeps_unfinished_and_host_status_separate | iris/runtime/chat_context.py:task_state |
| [tests/test_document_contracts.py:156](../../../tests/test_document_contracts.py#L156) c15 | test_code_import_request_does_not_trigger_attachment_wiki_save | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [tests/test_document_contracts.py:157](../../../tests/test_document_contracts.py#L157) c11 | test_code_import_request_does_not_trigger_attachment_wiki_save | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [tests/test_document_contracts.py:158](../../../tests/test_document_contracts.py#L158) c11 | test_code_import_request_does_not_trigger_attachment_wiki_save | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [tests/test_execution_management_v2.py:208](../../../tests/test_execution_management_v2.py#L208) c11 | test_legacy_execution_metadata_is_not_injected_into_model_context | iris/runtime/chat_context.py:compact |
| [tests/test_local_skill.py:187](../../../tests/test_local_skill.py#L187) c15 | SkillRouterTests.match | iris/learning/skill_router.py:match_skill |
| [tests/test_past_chats.py:458](../../../tests/test_past_chats.py#L458) c8 | MainWindowPastChatsTests._go | iris/ui/window/main_window.py:MainWindow._with_past_chats |
| [tests/test_past_chats.py:511](../../../tests/test_past_chats.py#L511) c18 | MainWindowPastChatsTests.test_past_block_sits_right_before_the_users_message | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [tests/test_past_chats.py:537](../../../tests/test_past_chats.py#L537) c22 | MainWindowPastChatsTests.test_wiki_references_are_data_and_traits_are_not_injected_as_memory | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [tests/test_review_fixes.py:146](../../../tests/test_review_fixes.py#L146) c28 | PinnedStatusQuestionTests.test_status_questions_only | iris/ui/window/main_window.py:is_pinned_status_question |
| [tests/test_review_fixes.py:155](../../../tests/test_review_fixes.py#L155) c29 | PinnedStatusQuestionTests.test_status_questions_only | iris/ui/window/main_window.py:is_pinned_status_question |
| [tests/test_runtime_profile_integration.py:271](../../../tests/test_runtime_profile_integration.py#L271) c8 | test_resource_busy_preflight_reaches_user_as_actionable_error | iris/engine/_sidecar_main.py:_run_agent_turn |
| [tests/test_tone_router.py:79](../../../tests/test_tone_router.py#L79) c11 | test_classify_text_tone | services/voice_runtime/tone_router.py:classify_text_tone |
| [tests/test_tone_router.py:84](../../../tests/test_tone_router.py#L84) c11 | test_caution_wins_over_question | services/voice_runtime/tone_router.py:classify_text_tone |
| [tests/test_tone_router.py:89](../../../tests/test_tone_router.py#L89) c11 | test_long_text_falls_back_to_narration | services/voice_runtime/tone_router.py:classify_text_tone |
| [tests/test_tone_router.py:93](../../../tests/test_tone_router.py#L93) c11 | test_empty_text_is_neutral | services/voice_runtime/tone_router.py:classify_text_tone |
| [tests/test_tone_router.py:94](../../../tests/test_tone_router.py#L94) c11 | test_empty_text_is_neutral | services/voice_runtime/tone_router.py:classify_text_tone |
| [tests/test_tone_router.py:106](../../../tests/test_tone_router.py#L106) c15 | test_every_classified_tone_is_a_known_tone | services/voice_runtime/tone_router.py:classify_text_tone |
| [tests/test_voice_turn_logic.py:73](../../../tests/test_voice_turn_logic.py#L73) c68 | VoiceTurnLogicTests.setUp | iris/ui/window/main_window.py:MainWindow._should_dedupe_voice_text |
| [tests/test_voice_turn_logic.py:76](../../../tests/test_voice_turn_logic.py#L76) c47 | VoiceTurnLogicTests.setUp | iris/ui/window/main_window.py:MainWindow._strip_wake_word |
| [tests/test_voice_turn_logic.py:77](../../../tests/test_voice_turn_logic.py#L77) c55 | VoiceTurnLogicTests.setUp | iris/ui/window/main_window.py:MainWindow._is_self_echo_transcript |
| [tests/test_voice_turn_logic.py:78](../../../tests/test_voice_turn_logic.py#L78) c52 | VoiceTurnLogicTests.setUp | iris/ui/window/main_window.py:MainWindow._is_voice_stop_intent |
| [tests/test_voice_turn_logic.py:88](../../../tests/test_voice_turn_logic.py#L88) c8 | VoiceTurnLogicTests.test_voice_turn_does_not_touch_keyboard_draft | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [tests/test_voice_turn_logic.py:93](../../../tests/test_voice_turn_logic.py#L93) c8 | VoiceTurnLogicTests.test_duplicate_stt_is_ignored | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [tests/test_voice_turn_logic.py:94](../../../tests/test_voice_turn_logic.py#L94) c8 | VoiceTurnLogicTests.test_duplicate_stt_is_ignored | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [tests/test_voice_turn_logic.py:99](../../../tests/test_voice_turn_logic.py#L99) c8 | VoiceTurnLogicTests.test_stop_intent_requests_cancel_without_new_turn | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [tests/test_voice_turn_logic.py:104](../../../tests/test_voice_turn_logic.py#L104) c8 | VoiceTurnLogicTests.test_wake_word_off_accepts_plain_voice | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [tests/test_voice_turn_logic.py:109](../../../tests/test_voice_turn_logic.py#L109) c8 | VoiceTurnLogicTests.test_wake_word_on_requires_prefix | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [tests/test_voice_turn_logic.py:111](../../../tests/test_voice_turn_logic.py#L111) c8 | VoiceTurnLogicTests.test_wake_word_on_requires_prefix | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [tests/test_voice_turn_logic.py:117](../../../tests/test_voice_turn_logic.py#L117) c8 | VoiceTurnLogicTests.test_followup_window_skips_wake_word_requirement | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [tests/test_voice_turn_logic.py:123](../../../tests/test_voice_turn_logic.py#L123) c8 | VoiceTurnLogicTests.test_self_echo_transcript_is_ignored | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [tests/test_voice_turn_logic.py:129](../../../tests/test_voice_turn_logic.py#L129) c8 | VoiceTurnLogicTests.test_barge_in_off_blocks_tts_period_input | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [tests/test_voice_turn_logic.py:135](../../../tests/test_voice_turn_logic.py#L135) c8 | VoiceTurnLogicTests.test_barge_in_requests_cancel_and_keeps_voice_turn | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [tests/test_voice_turn_logic.py:142](../../../tests/test_voice_turn_logic.py#L142) c8 | VoiceTurnLogicTests.test_barge_in_during_tts_only_still_cancels | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [tests/test_voice_turn_logic.py:152](../../../tests/test_voice_turn_logic.py#L152) c8 | VoiceTurnLogicTests.test_barge_in_disabled_skips_cancel_while_busy | iris/ui/window/main_window.py:MainWindow._submit_voice_turn |
| [tests/test_wave17_adaptive_context.py:30](../../../tests/test_wave17_adaptive_context.py#L30) c36 | TestWave17AdaptiveContext.test_small_context_keeps_relevant_schemas_and_defers_the_rest | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave17_adaptive_context.py:39](../../../tests/test_wave17_adaptive_context.py#L39) c28 | TestWave17AdaptiveContext.test_small_context_keeps_relevant_schemas_and_defers_the_rest | iris/engine/tool_surface.py:dispatch_iris_bridge |
| [tests/test_wave17_adaptive_context.py:112](../../../tests/test_wave17_adaptive_context.py#L112) c36 | TestWave17AdaptiveContext.test_tool_schema_budget_respects_space_left_by_messages | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave17_adaptive_context.py:120](../../../tests/test_wave17_adaptive_context.py#L120) c24 | TestWave17AdaptiveContext.test_mixed_local_file_and_mcp_prefer_their_own_bindings | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave17_adaptive_context.py:140](../../../tests/test_wave17_adaptive_context.py#L140) c24 | TestWave17AdaptiveContext.test_attached_file_read_beats_discovery_under_small_context | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave17_adaptive_context.py:154](../../../tests/test_wave17_adaptive_context.py#L154) c24 | TestWave17AdaptiveContext.test_small_context_exposes_named_skill_tools_for_skill_request | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave17_adaptive_context.py:163](../../../tests/test_wave17_adaptive_context.py#L163) c24 | TestWave17AdaptiveContext.test_small_context_exposes_session_search_for_past_chat_request | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave17_adaptive_context.py:183](../../../tests/test_wave17_adaptive_context.py#L183) c28 | TestWave17AdaptiveContext.test_small_context_exposes_routine_and_vision_tools_for_named_requests | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave17_adaptive_context.py:197](../../../tests/test_wave17_adaptive_context.py#L197) c24 | TestWave17AdaptiveContext.test_attachment_guidance_does_not_override_the_requested_tool | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave17_adaptive_context.py:215](../../../tests/test_wave17_adaptive_context.py#L215) c28 | TestWave17AdaptiveContext.test_small_context_exposes_basic_orchestration_tools_when_requested | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave17_adaptive_context.py:328](../../../tests/test_wave17_adaptive_context.py#L328) c12 | TestWave17AdaptiveContext.test_unreachable_ollama_is_reported_before_core_initialization | iris/engine/_sidecar_main.py:_run_agent_turn |
| [tests/test_wave17_adaptive_context.py:336](../../../tests/test_wave17_adaptive_context.py#L336) c12 | TestWave17AdaptiveContext.test_missing_ollama_metadata_is_reported_before_core_initialization | iris/engine/_sidecar_main.py:_run_agent_turn |
| [tests/test_wave18_context_gui.py:15](../../../tests/test_wave18_context_gui.py#L15) c13 | test_simple_local_chat_has_small_system_prompt | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [tests/test_wave18_context_gui.py:27](../../../tests/test_wave18_context_gui.py#L27) c13 | test_connected_service_request_uses_compact_agent_tool_guidance | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [tests/test_wave18_context_gui.py:39](../../../tests/test_wave18_context_gui.py#L39) c13 | test_memory_update_request_does_not_carry_unrelated_ui_manual | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [tests/test_wave18_context_gui.py:51](../../../tests/test_wave18_context_gui.py#L51) c13 | test_attached_image_vision_request_keeps_room_for_tool_schema | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [tests/test_wave18_context_gui.py:63](../../../tests/test_wave18_context_gui.py#L63) c13 | test_past_chat_search_request_keeps_room_for_search_result | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [tests/test_wave18_context_gui.py:80](../../../tests/test_wave18_context_gui.py#L80) c17 | test_agent_orchestration_requests_keep_room_for_tool_schema | iris/ui/window/main_window.py:MainWindow._chat_messages_with_project_context |
| [tests/test_wave18_hotfix3_phase02.py:48](../../../tests/test_wave18_hotfix3_phase02.py#L48) c15 | test_compaction_uses_input_budget_and_keeps_source_and_current_work | iris/runtime/chat_context.py:compact |
| [tests/test_wave18_hotfix3_phase02.py:53](../../../tests/test_wave18_hotfix3_phase02.py#L53) c15 | test_compaction_uses_input_budget_and_keeps_source_and_current_work | iris/runtime/chat_context.py:compact |
| [tests/test_wave18_hotfix3_phase02.py:82](../../../tests/test_wave18_hotfix3_phase02.py#L82) c11 | test_compaction_preserves_middle_constraint_without_benchmark_records | iris/runtime/chat_context.py:compact |
| [tests/test_wave18_hotfix3_phase02.py:103](../../../tests/test_wave18_hotfix3_phase02.py#L103) c8 | test_reset_and_failed_compaction_leave_original_safe | iris/runtime/chat_context.py:compact |
| [tests/test_wave18_hotfix3_phase02.py:117](../../../tests/test_wave18_hotfix3_phase02.py#L117) c15 | test_reset_and_failed_compaction_leave_original_safe | iris/runtime/chat_context.py:compact |
| [tests/test_wave18_hotfix3_phase03.py:35](../../../tests/test_wave18_hotfix3_phase03.py#L35) c15 | test_context_controls_are_per_chat_and_tooltip_is_honest | iris/runtime/chat_context.py:compact |
| [tests/test_wave18_hotfix3_phase03.py:203](../../../tests/test_wave18_hotfix3_phase03.py#L203) c15 | test_gauge_reads_active_chat_again_after_switch_and_compaction | iris/runtime/chat_context.py:compact |
| [tests/test_wave18_product_lifecycle.py:36](../../../tests/test_wave18_product_lifecycle.py#L36) c19 | test_failed_pdf_child_preserves_existing_target_and_leaves_no_new_partial | iris/knowledge/pdf_export.py:save_pdf |
| [tests/test_wave18_product_lifecycle.py:37](../../../tests/test_wave18_product_lifecycle.py#L37) c19 | test_failed_pdf_child_preserves_existing_target_and_leaves_no_new_partial | iris/knowledge/pdf_export.py:save_pdf |
| [tests/test_wave18_product_lifecycle.py:50](../../../tests/test_wave18_product_lifecycle.py#L50) c17 | test_pdf_cancel_before_spawn_preserves_target | iris/knowledge/pdf_export.py:save_pdf |
| [tests/test_wave18_product_lifecycle.py:81](../../../tests/test_wave18_product_lifecycle.py#L81) c17 | test_pdf_cancel_during_child_kills_it_and_removes_staging | iris/knowledge/pdf_export.py:save_pdf |
| [tests/test_wave18_tool_surface_compact.py:22](../../../tests/test_wave18_tool_surface_compact.py#L22) c20 | test_compact_prompt_keeps_explicit_get_state_token_visible | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave18_tool_surface_compact.py:37](../../../tests/test_wave18_tool_surface_compact.py#L37) c20 | test_compact_surface_has_get_state_ambient_visibility | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave18_tool_surface_compact.py:52](../../../tests/test_wave18_tool_surface_compact.py#L52) c20 | test_compact_todo_intent_keeps_get_state_ambient | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave19_document_intelligence.py:71](../../../tests/test_wave19_document_intelligence.py#L71) c12 | test_system_teaching_uses_generic_document_workflow | iris/system/iris_agent_memory_nudge.py:_nudge_block |
| [tests/test_wave19_document_intelligence.py:83](../../../tests/test_wave19_document_intelligence.py#L83) c4 | test_old_memory_teaching_is_migrated_without_deleting_user_memory | iris/system/iris_agent_memory_nudge.py:ensure_memory_nudge |
| [tests/test_wave19_final_recovery.py:48](../../../tests/test_wave19_final_recovery.py#L48) c16 | test_first_provider_request_has_execution_and_attachment_contract | iris/ui/chat/file_write_claim.py:requires_file_execution |
| [tests/test_wave19_final_recovery.py:132](../../../tests/test_wave19_final_recovery.py#L132) c22 | test_implementation_requires_file_evidence_on_both_surfaces | iris/engine/runtime.py:_explicit_completion_requirement |
| [tests/test_wave19_final_recovery.py:134](../../../tests/test_wave19_final_recovery.py#L134) c15 | test_implementation_requires_file_evidence_on_both_surfaces | iris/engine/runtime.py:_missing_completion_evidence |
| [tests/test_wave19_final_recovery.py:135](../../../tests/test_wave19_final_recovery.py#L135) c15 | test_implementation_requires_file_evidence_on_both_surfaces | iris/engine/runtime.py:_missing_completion_evidence |
| [tests/test_wave19_final_recovery.py:140](../../../tests/test_wave19_final_recovery.py#L140) c19 | test_implementation_requires_file_evidence_on_both_surfaces | iris/engine/runtime.py:_missing_completion_evidence |
| [tests/test_wave19_final_recovery.py:142](../../../tests/test_wave19_final_recovery.py#L142) c15 | test_implementation_requires_file_evidence_on_both_surfaces | iris/engine/runtime.py:_missing_completion_evidence |
| [tests/test_wave19_final_recovery.py:144](../../../tests/test_wave19_final_recovery.py#L144) c15 | test_implementation_requires_file_evidence_on_both_surfaces | iris/engine/runtime.py:_explicit_completion_requirement |
| [tests/test_wave19_final_recovery.py:252](../../../tests/test_wave19_final_recovery.py#L252) c18 | test_ide_command_verification_needs_exit_code | iris/engine/runtime.py:_explicit_completion_requirement |
| [tests/test_wave19_final_recovery.py:254](../../../tests/test_wave19_final_recovery.py#L254) c11 | test_ide_command_verification_needs_exit_code | iris/engine/runtime.py:_missing_completion_evidence |
| [tests/test_wave19_final_recovery.py:255](../../../tests/test_wave19_final_recovery.py#L255) c11 | test_ide_command_verification_needs_exit_code | iris/engine/runtime.py:_missing_completion_evidence |
| [tests/test_wave19_final_recovery.py:256](../../../tests/test_wave19_final_recovery.py#L256) c15 | test_ide_command_verification_needs_exit_code | iris/engine/runtime.py:_missing_completion_evidence |
| [tests/test_wave19_hotfix_phase01.py:112](../../../tests/test_wave19_hotfix_phase01.py#L112) c12 | test_verified_local_gpt_oss_does_not_need_cloud_credentials | iris/engine/_sidecar_main.py:_run_agent_turn |
| [tests/test_wave19_hotfix_phase02.py:15](../../../tests/test_wave19_hotfix_phase02.py#L15) c20 | names | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave19_hotfix_phase02.py:41](../../../tests/test_wave19_hotfix_phase02.py#L41) c27 | test_missed_selection_can_recover_without_catalog_in_prompt | iris/engine/tool_surface.py:assemble_iris_model_tools |
| [tests/test_wave19_hotfix_phase02.py:44](../../../tests/test_wave19_hotfix_phase02.py#L44) c23 | test_missed_selection_can_recover_without_catalog_in_prompt | iris/engine/tool_surface.py:dispatch_iris_bridge |
| [tests/test_wave19_hotfix_phase02.py:46](../../../tests/test_wave19_hotfix_phase02.py#L46) c27 | test_missed_selection_can_recover_without_catalog_in_prompt | iris/engine/tool_surface.py:dispatch_iris_bridge |
| [tests/test_wave19_hotfix_phase02.py:215](../../../tests/test_wave19_hotfix_phase02.py#L215) c13 | test_continuation_uses_recent_user_task_for_tool_selection | iris/engine/tool_surface.py:selection_request |
| [tests/test_wiki_batch_save.py:28](../../../tests/test_wiki_batch_save.py#L28) c22 | WikiBatchSaveTests.test_save_request_keeps_every_attachment | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [tests/test_wiki_batch_save.py:79](../../../tests/test_wiki_batch_save.py#L79) c30 | WikiBatchSaveTests.test_reattach_without_words_stays_on_the_batch | iris/knowledge/wiki_save_intent.py:followup_wiki_save |
| [tests/test_wiki_batch_save.py:80](../../../tests/test_wiki_batch_save.py#L80) c20 | WikiBatchSaveTests.test_reattach_without_words_stays_on_the_batch | iris/knowledge/wiki_save_intent.py:followup_wiki_save |
| [tests/test_wiki_batch_save.py:85](../../../tests/test_wiki_batch_save.py#L85) c30 | WikiBatchSaveTests.test_reattach_without_words_stays_on_the_batch | iris/knowledge/wiki_save_intent.py:followup_wiki_save |
| [tests/test_wiki_batch_save.py:88](../../../tests/test_wiki_batch_save.py#L88) c26 | WikiBatchSaveTests.test_status_question_stays_with_the_agent | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [tests/test_wiki_batch_save.py:89](../../../tests/test_wiki_batch_save.py#L89) c25 | WikiBatchSaveTests.test_status_question_stays_with_the_agent | iris/knowledge/wiki_save_intent.py:keep_wiki_batch |
| [tests/test_wiki_batch_save.py:90](../../../tests/test_wiki_batch_save.py#L90) c24 | WikiBatchSaveTests.test_status_question_stays_with_the_agent | iris/knowledge/wiki_save_intent.py:keep_wiki_batch |
| [tests/test_wiki_batch_save.py:91](../../../tests/test_wiki_batch_save.py#L91) c24 | WikiBatchSaveTests.test_status_question_stays_with_the_agent | iris/knowledge/wiki_save_intent.py:keep_wiki_batch |
| [tests/test_wiki_batch_save.py:94](../../../tests/test_wiki_batch_save.py#L94) c18 | WikiBatchSaveTests.test_write_user_note_refuses_attached_documents | iris/knowledge/wiki_save_intent.py:reject_attachment_rewrite |
| [tests/test_wiki_batch_save.py:98](../../../tests/test_wiki_batch_save.py#L98) c25 | WikiBatchSaveTests.test_write_user_note_refuses_attached_documents | iris/knowledge/wiki_save_intent.py:reject_attachment_rewrite |
| [tests/test_wiki_batch_save.py:99](../../../tests/test_wiki_batch_save.py#L99) c25 | WikiBatchSaveTests.test_write_user_note_refuses_attached_documents | iris/knowledge/wiki_save_intent.py:reject_attachment_rewrite |
| [tests/test_wiki_original_forced.py:46](../../../tests/test_wiki_original_forced.py#L46) c24 | WikiOriginalForcedTests.test_document_saves_bypass_hermes | iris/ui/wiki_turn.py:local_document_wiki_save_enabled |
| [tests/test_wiki_original_forced.py:89](../../../tests/test_wiki_original_forced.py#L89) c18 | WikiOriginalForcedTests.test_parse_pdf_attachment_is_document_source | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [tests/test_wiki_original_forced.py:152](../../../tests/test_wiki_original_forced.py#L152) c25 | WikiOriginalForcedTests.test_local_wiki_save_documents_only_skips_answer | iris/ui/window/main_window.py:MainWindow._try_local_wiki_save |
| [tests/test_wiki_save_flow.py:13](../../../tests/test_wiki_save_flow.py#L13) c14 | check_save_answer_with_sources | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [tests/test_wiki_save_flow.py:27](../../../tests/test_wiki_save_flow.py#L27) c11 | check_new_research_still_reaches_agent | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [tests/test_wiki_save_flow.py:33](../../../tests/test_wiki_save_flow.py#L33) c11 | check_no_answer_does_not_invent_content | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [tests/test_wiki_save_flow.py:34](../../../tests/test_wiki_save_flow.py#L34) c11 | check_no_answer_does_not_invent_content | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [tests/test_wiki_save_flow.py:58](../../../tests/test_wiki_save_flow.py#L58) c14 | check_pdf_attachment_import | iris/knowledge/wiki_save_intent.py:parse_wiki_save_request |
| [tests/test_wiki_selected_model.py:104](../../../tests/test_wiki_selected_model.py#L104) c27 | test_classifier_uses_selected_model | iris/knowledge/wiki_filing.py:open_classifier |

## 11. 조사 한계

검색 적중 1,570개 파일을 각각 독립 의미규칙으로 번호화했다는 주장은 하지 않는다. 테스트·문서·프로토콜·수학/자원 fallback의 많은 적중은 실행 경로 소유권에 따라 제외했다. 위 원장은 확인된 제품 진입점과 추가 Core 경로의 근거 목록이며, 모든 가능한 플러그인·스크립트의 무규칙성을 증명하는 형식 검증은 아니다.

실행 중 객체의 실효 설정/이미 로드된 함수, 외부 MCP 서버 내부, 제3자 Skill 외부 script/원격서비스는 읽은 소스와 동일하다고 보증하지 않는다. [상태와 진입 판정](03_PHASE01_STATUS.md), [마이그레이션 설계](02_MIGRATION_DESIGN.md)를 함께 참조한다.


## Phase 02 추가 발견 (2026-12-03)

기존 감사 원장은 당시 상태를 보존한다. 아래는 구현 중 발견한 활성 경로의 보완이다.

- **E01 추가 — Worker 메모리 사전조회:** `IrisAgentChatWorker._run_internal()`이 local Ollama 요청마다 `MemoryStore.recall_context(user_text)`를 호출하고 검색 결과를 user 메시지로 주입했다. Sidecar의 `skip_memory=True`와 별개였다. Phase 02에서 호출·전달 인자를 제거했다. 명시적인 memory 도구와 저장소 권한은 유지한다.
- **E18 추가 — 도구 노출 누락:** `project.find_similar`는 Registry에 있었으나 SpeakGrant가 없어 모델에서 직접 발견하지 못했다. 기존 함수의 바인딩을 추가했다. `project.open_similar`의 자동 첫 후보 열기는 후보 반환으로 바꾸고 실제 열기는 `ide.open_folder`의 명시 호출에 맡겼다.
- **E05 추가 — 설치 입력 재개 경계:** pending 인증정보/디렉터리 입력이 소유 대화와 연결되지 않았고 Worker 재개 시 project_root가 빠졌다. session_id/request_id/project_root를 보존하고 다른 대화·잘못된 입력은 모델에 보내지 않는다. 인증정보 표시도 마스킹한다.
- **E09/E22 보완 — 완료 기록:** GUI는 검증된 표시 결과를 저장하고 검증 실패는 unverified로 기록한다. 검증 예외도 원래 성공 문장을 저장하지 않는다. NativeGateway는 TurnFinished의 partial/unverified를 보존한다.

Phase 02 변경·검증 및 실제 설치본과의 차이는 `04_REQUEST_AND_EXECUTION_REPORT.md`를 따른다.
