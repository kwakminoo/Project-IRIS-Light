# Wave 1.9 Phase 04 — Final Rule Removal Report

기준일: 2026-12-04 KST. 최종 감사 HEAD: `8b12ed586dd9041cd453bdd4050c247e5a2c5134` + 이번 작업 diff.

## 판정과 범위

**확인한 제품 GUI/Worker → Engine → Sidecar → 설치 Core 경로에서는 자연어 요청으로 작업을 대신 선택·실행하거나, 답변 문장으로 완료/추가 실행을 결정하는 활성 경로를 발견하지 않았다.** 실제 모델의 도구 선택과 실행 증거는 [07 보고서](07_MODEL_VALIDATION_REPORT.md)에 따로 평가했다.

이는 저장소 전체에서 모든 의미 분류 코드가 삭제됐다는 뜻이 아니다. TTS 어조 분류, 제품이 사용하지 않는 upstream CLI/Gateway 선택 기능, 호출이 끊긴 분류 helper는 남아 있다. 해당 범위와 활성 조건을 아래에 공개한다. 외부 MCP 서버와 사용자 설치 스킬 전체에 대한 무규칙 보증도 하지 않는다.

Phase 01~03 보고서만 재인용하지 않고 현재 호출자, 함수 정의, 설치 Core, Overlay, 실제 provider 요청과 Host 기록을 확인했다. 감사 재현: `python -X utf8 docs/code-review/wave19-model-driven/phase04-evidence/audit.py`.

## 같은 원장으로 비교한 집계

Phase 01의 R=책임 묶음, C=predicate family, E=실행 경로, 함수=(파일, qualified name) 정의를 유지한다. 표의 수치는 서로 다른 단위이므로 합산하지 않는다.

| 항목 | 개선 전 | 개선 후 |
|---|---:|---:|
| 요청 분류 경계 함수 표본 | 13개 정의, 제품 경로에서 사용 | 9개 정의 삭제, 4개 미사용 정의 잔존; 제품 호출 0 |
| Semantic Decision R 묶음 | 30 | 제품 작업 오케스트레이션 활성 0; 별도 범위 R43/R64/R68 잔존 |
| 모델 우회 실행 경로 | E01/E03/E05/E06/E07/E08/E09/E11의 8개 원장 경로 | 해당 제품 우회 경로 0 |
| Implicit Execution R 묶음 | 10 | 제품 작업 실행 활성 0; 별도 Core inline-shell R44만 조건부 잔존 |
| 자연어 완료 판단 R 묶음 | R21/R23/R24/R25/R26/R27/R29/R31/R39/R40의 10개 | 해당 제품 완료 판단 0 |
| 작업별 자동 복구 R 묶음 | R23/R26/R30/R34/R35/R40/R41의 7개 | 해당 제품 자동 복구 0 |
| 안전·실행 검증 책임 R 묶음 | 17 | 17개 책임 보존; 일부 구현은 typed Host 검증으로 이관 |
| 감사 선정 함수 정의 | 185 | 112 잔존, **73 삭제** |
| Semantic/Implicit 이관 대상 | 40 R 묶음 | **36개 제품 경로 제거·분리·비활성**, 4개 별도 범위 명시 |
| E 원장 | 25개 | **19개 변경 경로**, 6개 기본 경로 유지 |

13개 함수 표본은 `classify_turn`, `turn_has_grounding_material`, `wants_wiki_lookup`, `wants_iris_structure`, `is_wiki_save_intent`, `wants_summarize`, `parse_wiki_save_request`, `keep_wiki_batch`, `followup_wiki_save`, `is_pdf_save_intent`, `match_skill`, `match_intent`, `parse_extension_request`다. 마지막 4개 정의는 남지만 제품 진입점에서 호출하지 않는다. 모든 helper의 수를 이 표본 수로 가장하지 않는다.

73은 **정의 삭제 수**다. 책임 이관·이름 변경 가능성을 판정한 규칙 수가 아니다. R36개는 혼합 책임의 기술·안전 부분을 유지하거나 호출을 제거한 경우를 포함하므로 “36개 함수/정규식을 물리 삭제”라고 읽으면 안 된다. Phase 04 자체에서는 이 73개 함수를 추가 삭제하지 않았다. Phase 02·03 누적 결과를 현재 AST로 재집계했다.

Phase 01 C214개는 Semantic98/Implicit29/Technical24/Legacy14/Validation49개로 재확인했다. 기존 AST 판단식967개에는 보안·파싱·복합 조건이 섞여 있다. 이를 “967개 의미 규칙 삭제”로 계산하지 않았다. 함수별 전후 존재 여부와 원래 C 목록 전체는 [정적 감사 JSON](phase04-evidence/static-runtime-audit.json)에 있다.

## R 항목 처분

| 항목 | 현재 상태와 호출 경계 |
|---|---|
| R01–04, R06–07 | `_with_past_chats`는 launch만 수행. 자연어 웹/위키/코드 사전조회, URL/폴더 확장, wiki 로컬 저장 호출 제거. 명시 첨부 준비는 유지 |
| R10–12 | 첨부 존재만으로 새 메모 쓰기 차단 없음. 명시 경로 존중, 미지정 inbox. `file_user_note`에서 classifier 호출 없음 |
| R13–18 | PDF/IDE/폴더/설치/학습/모니터/통화 자연어 인터셉트 호출 제거. 버튼과 명시 Native 도구, pending 보안 입력, 통화 상태 검사는 유지 |
| R21–27, R29–31 | 파일 goal, 완료문구, 질문/약속, 키워드 필수행동, fence 자동쓰기, Host 추가 read, followthrough 제거. 실제 typed 실행 증거만 검증 |
| R32 | 요청과 무관한 discovery 표면. 모델이 query와 정확한 도구명을 선택. 검색 query의 이름/설명 ranking은 유지 |
| R34–38 | 작업별 diagram/shell nudge 및 implementation policy 제거. 고정 문구→도구 순서 대신 일반 기능·권한·증거 계약. v46 설치 지침으로 정렬 |
| R39–41 | 설치 Core의 final에서 자연어 ack/continue 재진행 호출 없음. 도구 이름 fuzzy 치환 없이 잘못된 이름을 모델에 반환. 미사용 helper 정의는 남음 |
| R45 | 일반 요청의 extension parser 호출 없음. 승인된 설치의 README CLI placeholder 파싱과 secure pending 입력만 사용 |
| R47 | 일반 후보 검색은 보존, Iris 이름 boost 및 top-match 자동 열기 없음. 명시 path로 열기 |
| R08/09/28/49/50 | 주요 미사용 Wiki parser/claim/name-plan/image-pipe 제거 |
| R48/51 | 미사용 `is_run_request` 및 history 자료 helper 일부 잔존. 제품의 암묵 실행과 연결되지 않음 |
| R05/33/46/53/63/66/71 | 명시 입력 파싱, discovery, protocol, context/coverage, 평가 transport 유지 |
| R54 | progress `ok` 문자열 성공 카운트 제거; 구조화 결과로 대체 |
| R19/20/42/52/55–62/65/67/69/70/72 | 상태·승인·세션·취소·경로·스키마·evidence·프로토콜·기록 책임 보존. R52의 파일 검증은 Host readback으로 이관 |

36개 이관 R 목록: `01,02,03,04,06,07,10,11,12,13,14,15,16,17,18,21,22,23,24,25,26,27,29,30,31,32,34,35,36,37,38,39,40,41,45,47`.

## 변경된 실행 경로

변경 E 목록: `E01,E02,E03,E04,E05,E06,E07,E08,E09,E10,E11,E12,E13,E14,E15,E16,E18,E19,E22` — 19개. E04와 E19에는 이미 비활성이던 레거시 정리가 포함된다. 실행 경로 19를 19개의 독립 활성 취약점으로 계산하지 않는다.

E00 큐/세션, E17 별도 Core skill preprocess, E20 권한 경계, E21 TTS, E23 공식 transport, E24 upstream 선택 기능의 기본 경로는 유지한다. E23은 공통 Sidecar/Core 변경을 공유하지만 중복 경로 제거 수로 다시 더하지 않는다.

```text
개선 전
사용자 → 자연어 분류/자료 선조회/로컬 인터셉트 → 모델
       → 키워드 도구 표면 → fuzzy/강제 실행 → Host 추가 read/fence write
       → 완료문구/약속 판단 → 추가 턴 → 표시·학습 기록

개선 후
사용자 + 명시 첨부/이력 → 모델
       → 모델 query로 discovery/describe → 모델의 exact tool call
       → schema·session·approval·path·cancel 검증 → Native/MCP
       → 실제 결과 + Host evidence → 모델의 재시도/중단/상태 보고
       → Host의 typed 증거 검증 → 원문·표시·상태·출처 분리 기록
```

## 이번 Phase에서 수정한 배포 및 통합 결함

1. **중복 설치 Skill 선택 문제(LEGACY/CONTEXT).** `list_iris_agent_skills`가 이름순으로 먼저 만난 `skills/iris-agent` 구버전 사본을 선택했다. 동기화된 `skills/iris-control`을 우선하도록 수정했다. 회귀를 먼저 실패시켰고 수정 후 통과했다. 구버전 사본이나 사용자 파일은 삭제하지 않았다.
2. **없는 보고 도구 요구(CONTEXT).** 공식 benchmark 및 제한된 tool catalog에도 `todo_list operation=report`를 요구했다. benchmark 여부나 사용자 문장 대신 실제 `allowed_actions`에 `todo.manage`가 있는지로 지침을 구성한다. 도구가 있는 제품 지침은 이전 문자열과 동일하다. 모델에게 추가 도구를 강제하거나 대신 호출하지 않는다.
3. **설치 홈 정렬(ENVIRONMENT).** Tool Choice를 기존 setter로 `required→auto`, 관리 memory 지침을 기존 함수로 `v45→v46`, 변경된 `iris-work-start`/`iris-wiki` 관리 문서를 소스와 일치시켰다. 관리 파일의 전후 hash와 백업 경로는 [동기화 기록](phase04-evidence/runtime-sync.json)에 있다. 일반 사용자 문서/메일은 변경하지 않았다.

## 실제 Core·Sidecar·Overlay

- 현재 선택 Core: `C:/Users/kwakm/.iris-light/agent/iris-agent.slot-891c17b9e91249e3`. Phase 03 보고서에 있던 이전 슬롯을 현재 슬롯으로 오인하지 않았다.
- vendor 추적 파일 **2,901개**와 현재 슬롯의 텍스트 개행 정규화 비교: 차이 **0**. 설치 manifest 검증 통과, 버전 `0.1.2+iris.a382af23`.
- tool-choice Overlay 원본과 설치 `agent/tool_choice.py` 일치. 실제 추론은 해당 슬롯 Python과 저장소 `_sidecar_main.py`를 새 프로세스로 실행했다.
- 설치 홈 기본값은 이제 Auto. 테스트 home도 Auto. 실제 provider payload는 `tool_choice`를 생략하는 Auto 계약이며 required/forced tool 이름은 없었다.
- 12개 기본 시나리오는 격리 home에서 수행했다. 설치 사용자 MCP 전체, GUI 재실행/음성 UI 전체를 검증한 것은 아니다. 관리 지침 선택은 실제 설치 catalog 조회 및 회귀로 확인했다.
- 진행 중 외부 커밋으로 HEAD가 `8b12ed58`로 바뀌며 기존 변경과 초기 검증 실행기까지 포함됐다. 이 작업은 커밋·리셋을 수행하지 않았다. 최종 소스 hash를 증거에 남겼다.

## 남은 항목과 실제 활성 조건

| 항목 | 활성 조건 / 유지·미처리 이유 |
|---|---|
| R43 memory trivial classifier | upstream memory manager 활성 시. 제품 Sidecar는 `skip_memory=True`; 제품 선조회 없음 |
| R44 inline shell | 별도 Core skill preprocess와 inline-shell opt-in 설정에서만. 제품 `skill.view`는 텍스트 읽기이며 실행하지 않음 |
| R64 TTS tone classifier | TTS가 말투를 고를 때 활성. 작업 유형/도구/권한/완료를 결정하지 않음. 전역 의미 분류 0이라고 주장하지 않음 |
| R68 goal judge | upstream Gateway의 명시 `/goal` 활성 시. 제품 Native Gateway/Sidecar와 별도 입구이며 현재 테스트에서 사용하지 않음 |
| 미사용 분류/복구 helper | 호출자 없는 `skill_router`, `match_intent`, PDF 의도/parser, Core ack/name repair 등. 물리적 dead-code 정리 부채 |
| `material_excerpt.build_material_block` | 미사용 MaterialReadWorker 내부에 제거된 import의 `is_pdf_save_intent` 참조가 남음. 현재 제품 요청 경로에서 worker 생성 호출 없음. 재사용 전 정리 필요 |
| 이전 `skills/iris-agent` 사본 | 제품 catalog에서 같은 이름의 관리 사본이 우선. 외부 upstream CLI가 독자 loader로 읽는 경우까지 이 변경의 보증 범위가 아님 |
| M05 및 제3자 Skill | 명시 선택된 외부 절차 문서. 사용자 설치 자료를 임의 수정하지 않았으며 모든 외부 스크립트를 감사하지 않음 |

따라서 **제품 작업 오케스트레이션의 활성 의미 규칙/암묵 작업 실행은 0으로 판정**, 전체 저장소와 모든 opt-in/외부 입구의 절대적 0은 판정하지 않는다.
