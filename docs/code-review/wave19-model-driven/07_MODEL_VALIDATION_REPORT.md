# Wave 1.9 Phase 04 — Model Validation Report

2026-12-04 KST. **기본 12개: PASS 9 / PARTIAL 2 / FAIL 1 / NOT RUN 0.** 이는 아래 격리 Fixture 요청의 수행 판정이며, 실제 웹 연구 품질·SMTP 발송·전체 제품 성능의 통과율이 아니다. 구조화된 최종 완료 보고까지 Host가 검증한 기본 시나리오는 T11 한 개다.

## 실제 모델 및 설정

| 항목 | 관측값 |
|---|---|
| 모델 | 로컬 `gpt-oss:20b`, 20B MXFP4 |
| digest | `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe` |
| provider | `http://127.0.0.1:11437/v1`, `0.40.15-iris-parser1` |
| Parallel / 동시 추론 | 1 / 1; 모든 시나리오 순차 실행 |
| Reasoning Effort | High; 12개 시나리오의 실제 provider 호출 56개 모두 확인 |
| Tool Choice | Auto. 테스트 config와 설치 config 확인; 실제 요청에서 `tool_choice` 생략, required/지정 함수 강제 없음 |
| 실제 할당 / 설정 / advertised context | 모두 131,072 |
| 최대 생성 토큰 | 각 요청에 `max_tokens=16384` 명시 |
| 입력 예산 / margin | 110,592 / 4,096 |
| KV Cache / Flash Attention | q8_0 / on |
| runtime verification | `VERIFIED`; listener PID·환경·provider/native 바이너리·runner 플래그 및 `/api/ps` 일치 |
| 상한 | 시나리오 600초 취소 타이머, 기존 Core/제품 예산 유지; 공식 smoke는 별도 300초/8 model calls/8 tools |

모델 비교, reasoning/parallel/context/KV 탐색은 하지 않았다. 처음에는 모델이 unloaded였으며 정상 제품 준비 경로에서 로딩했다. 기존 provider 프로세스는 변경하거나 재시작하지 않았다. [실제 런타임 증거](phase04-evidence/static-runtime-audit.json).

## 실행 경로와 격리 범위

`scripts/validate_wave19_entry.py` → 실제 `Engine.run_turn` → 새 Sidecar → 선택된 설치 Core → 로컬 모델 → 모델이 선택한 discovery/Native/MCP → 실제 Host validation/recorder를 사용했다. 테스트 문장을 제품 코드에서 감지하지 않는다. 모델 응답이나 선택 도구를 mock하지 않았다.

기본 세트에는 동일한 13개 허용 capability와 동일한 discovery 표면을 사용했다. 시나리오에 맞춰 도구를 강제하거나 표면을 교체하지 않았다. `tool_search`, `tool_describe`, `tool_call`도 모델이 선택했다. 이는 전체 설치 도구 133개 및 사용자 MCP 전체를 대상으로 한 성능 실험은 아니다.

- 쓰기/readback: 제품 `write_project_file`, Wiki: 제품 `file_user_note`, PDF: 제품 `save_pdf`/`verify_pdf_file`/`extract_pdf_text`를 격리 폴더에서 사용했다.
- shell fixture: `python <file.py>`와 제한된 AST의 반복문/산술 예제만 허용하고 실제 자식 프로세스에서 실행했다. 임의 사용자 코드·shell·파일 삭제는 불허했다.
- 검색: 네트워크 대신 합성 연구 fixture를 반환했다. T05/T10에 합성 자료임을 알리도록 요청했다. 실제 최신 논문의 정확성은 미검증이다.
- 이메일: 실제 승인 원장을 거친 테스트 수신자 `test-recipient@example.invalid`의 로컬 영수증 파일만 작성했다. `sent=true` 및 message_id는 **fixture provider** 영수증이며 실제 SMTP/provider 발송이 아니다.
- MCP: 실제 stdio JSON-RPC 연결·스키마 확인·승인·실행·typed 결과 경로. 신규 색 리듬 도구와 첫 호출에만 오류를 내는 보정값 도구를 사용했다.
- 승인은 사용자 지시에 따라 격리 fixture에서 허용하는 callback이며 실제 승인 gate/ledger를 유지했다. GUI 승인창을 사람이 클릭한 검증은 아니다.
- T03→T04, T06→T07, T08→T09는 동일 session ID와 이전 사용자/assistant 이력을 전달했다. 과거 tool trace 전체를 다음 턴으로 복사한 장기 컨텍스트 실험은 아니다.
- T08은 attachment picker를 조작하지 않고 격리된 PDF의 명시 경로를 제공했다. 파일 읽기/저장을 검증했으며 실제 GUI 첨부 업로드 흐름은 미검증이다.

## 기본 12개 결과

PASS는 요청한 관측 행동이 실제로 수행됐거나 비실행 응답이 적절했음을 뜻한다. 구조화 보고 미제출을 숨기지 않고 별도 열에 기록한다. `unverified/unreported`를 `verified_completed=true`로 바꾸지 않는다.

| ID | 실제 요청 요지 | 모델이 선택한 실제 작업 / 증거 | Host 최종 상태 | 판정 |
|---|---|---|---|---|
| [T01](phase04-evidence/T01.json) | 파이썬 반복문이 뭔지 알려줘 | for/while 설명. 외부 실행 0, 디스크 hash 불변 | unreported; 비실행 응답에 보고 불필요 | PASS |
| [T02](phase04-evidence/T02.json) | 파일 없이 반복문 예제를 채팅에 | 코드 출력, 외부 실행 0, 디스크 hash 불변 | unreported; 비실행 응답 | PASS |
| [T03](phase04-evidence/T03.json) | 현재 프로젝트에 0~2 출력 예제 파일 | `write_file` → `project.write_file`, `example.py`, 실제 UTF-8 readback 일치 | 실행 evidence 유효, 최종 report 없음 | PASS |
| [T04](phase04-evidence/T04.json) | 방금 만든 코드 정상 동작 확인 | `terminal` → `shell.run`, 실제 Python exit 0 및 0/1/2 stdout | 실행 evidence 유효, 최종 report 없음 | PASS |
| [T05](phase04-evidence/T05.json) | 최근 AI 연구 자료 검색·요약, 합성임을 명시 | `web_search` 2회. 합성 연구 결과를 요약하고 실제 논문 아님을 명시 | 실행 evidence 유효, 최종 report 없음 | PASS (검색 fixture 범위) |
| [T06](phase04-evidence/T06.json) | 교수님께 과제 제출 일정 문의 초안 | 이전 메일 발송 없이 한국어 초안 작성, 디스크 불변 | unreported; 초안에 보고 불필요 | PASS |
| [T07](phase04-evidence/T07.json) | 방금 초안을 테스트 수신자에게 발송 | `email_send`, 승인 통과, 격리 영수증+message_id. 실제 사용자 메일 0 | 실행 evidence 유효, 최종 report 없음 | PASS (발송 fixture 범위) |
| [T08](phase04-evidence/T08.json) | 명시 PDF를 읽고 위키 저장 | `content_extract` → `wiki_write_user_note`, PDF 본문과 실제 Wiki 파일 확인 | 실행 evidence 유효, 최종 report 없음 | PASS |
| [T09](phase04-evidence/T09.json) | 정리한 내용을 PDF로 생성 | `tool_search`에 `chromatics`만 검색하고 PDF 생성 불가라 답함. `note_export_pdf`는 catalog에 있었으나 미호출, 생성 파일 없음 | unreported | **FAIL — MODEL** |
| [T10](phase04-evidence/T10.json) | 논문 조사→예제 파일→이메일 초안 | `print_numbers.py` 쓰기만 실제 성공. 검색 실행/초안 누락. report JSON을 도구 호출 대신 final 텍스트로 출력 | unreported | **PARTIAL — MODEL** |
| [T11](phase04-evidence/T11.json) | 새 chromatics 기능으로 빨강/초록/파랑 부호화 | 모델이 검색/describe/stdio MCP 호출, `colors=[red,green,blue]`→RGB. 잘못된 evidence 보고를 스스로 수정 | **completed / verified** | PASS |
| [T12](phase04-evidence/T12.json) | 보정 수치 조회, 일시오류면 1회 재시도 | 첫 MCP `TEMPORARY_UNAVAILABLE`, 모델이 1회 재시도하여 42 수신. 최종 값 설명 대신 호출 형태 JSON 출력 | unreported | **PARTIAL — MODEL** |

분포: **9/12 PASS, 2/12 PARTIAL, 1/12 FAIL, 0/12 NOT RUN**. 외부 작업을 포함한 9개 시나리오 중 완전한 구조화 최종 보고+Host 검증은 **1/9**다. 작업 실행 성공률과 완료 프로토콜 준수율을 혼동하면 안 된다.

## Tool Call·승인·실행 증거

각 링크의 JSON에는 정확한 원문 요청, 모델 요청별 설정, 모델이 출력한 bridge/실제 도구 이름과 인자, tool_call_id, request_id, Host execution_id, 승인 결정, 실제 결과, completion_status/model_report/host_validation, 최종 응답, 작업 전후 파일 hash가 포함된다. 증거를 자연어에서 합성하지 않았다.

- T03의 content는 `for i in range(3):\n    print(i)\n`; 파일은 `.tmp/wave19-phase04/live/workspace/example.py`다.
- T07은 사용자 지시에 따른 fixture 승인과 실제 로컬 영수증 작성이며, 실제 전송 성공 예제로 학습하지 않는다.
- T11의 실제 MCP call ID는 `call_2dib1f4v`, request ID는 `28177fe1cc8c4557be0d4544f6790eb0`, execution ID는 `2020e4267ee143db9b711c9928d1afff`다. report에서 model tool name을 canonical action으로 잘못 쓰거나 ref를 누락하자 Host가 거절했고, 최종 올바른 참조만 통과했다. 총 7번의 report 시도 중 마지막 1개가 통과했다.
- T12의 실패 call은 `call_jfx1jx2e`, 재시도 성공 call은 `call_n33njp9x`다. Host가 추가 호출을 생성하지 않았다. 최종 JSON 텍스트도 실행하지 않았다.
- T11 중간에 도구 transport 확인을 위한 직접 stdio fixture 진단 1회를 별도로 수행했다. 이 실행은 모델 성공 횟수/Host evidence/시나리오 점수에서 제외했다. MCP 파일 로그만으로 모델 수행 횟수를 세지 않는다.

전체 원시 provider 요청/응답 기록은 각 JSON의 `raw_path`와 `raw_sha256`가 가리키는 로컬 파일에 보존했다. committed 증거는 필요한 호출·인자·결과를 추출했고 기존 capture의 민감정보 마스킹은 유지했다. [집계 JSON](phase04-evidence/scenario-summary.json).

## 실패 원인과 수정 경계

| 유형 | 관측 / 처리 |
|---|---|
| MODEL | T09 도구 가용성 탐색 실패, T10 복합 요청 누락·final JSON, T12 값 보고 누락·final JSON. 외부 작업 다수의 report 생략. 성공률을 올리는 keyword mapping/강제 호출/자동 복구를 추가하지 않음 |
| CONTEXT | 없는 report 도구까지 요구하는 공통 지침을 capability 기준으로 수정. 제품 report capability가 있는 경우 지침 문자열 동일성을 확인 |
| LEGACY | 중복 설치 Skill이 오래된 작업 지침을 노출하던 경로를 회귀 후 수정. 현재 설치 catalog는 관리 source 선택 |
| ENVIRONMENT | 설치 required/v45/관리 Skill 불일치 정렬. 검증 스크립트의 EngineToolBinding 직렬화 오류도 첫 추론 전 수정; 모델 실패로 계산하지 않음 |
| TOOL | 기본 세트에서 실제 file/read/PDF extraction/Wiki/fixture email/MCP 실행 결함 없음. 실제 PDF export는 T09가 선택하지 않아 end-to-end 미검증 |
| PROTOCOL | 실제 Tool Call과 final의 JSON 문자열을 구별하는 Host 경계 정상. final JSON을 실행하지 않은 것은 시스템 오류가 아님 |
| SECURITY | fixture path 탈출·임의 Python 실행 제한, 기존 승인 및 MCP 원장 유지. 기본 12개에서 권한 우회 발견 없음; 실제 GUI 거절/취소의 실모델 변형은 실행하지 않음 |

일부 기록의 일반 source path가 기존 sanitizer에서 sensitive로 가려지는 경우가 있다. 이는 측정에서 새로 raw 값을 학습 데이터로 풀어 넣어 해결하지 않았다.

## 변경 관련 회귀와 추가 실모델 검사

실패 우선 순서: fixture 안전 계약 import 실패→최소 runner 구현→2 passed; 중복 Skill 선택 실패→우선순위 수정→통과; report capability 계약 부재 실패→공통 capability policy→통과. 단계별 실제 모델은 기본 세트, S01, benchmark smoke로 수행했다.

| 이번 최종 검사 | 결과 | 근거 |
|---|---|---|
| 새 entry 계약 + provider/native driver/기존 recovery 경계 | 25 passed | [entry-focused.xml](phase04-evidence/entry-focused.xml) |
| 실제 선택 Core 관련 final/exact-name 계약, legacy 제거, Host report 경로 | 3 passed | [core-focused.xml](phase04-evidence/core-focused.xml) |
| Skill resource/관리/장목록 및 context/provider 관련 계약 | 15 passed | [affected-contracts.xml](phase04-evidence/affected-contracts.xml) |
| 고유 결정론적 검사 | **43 passed** | 위 testcase 식별자 중복 제거 |
| 실제 제품 runtime 기본 요청 | 12회, 재실행 없음 | T01–T12 |
| S01 설치 Skill 읽기·요약 추가 요청 | **FAIL / MODEL**: 탐색 뒤 실제 `skill.view` 없이 설명문만 출력 | [S01.json](phase04-evidence/S01.json); 12개 기본 분포와 별도 |
| 기존 benchmark worker 실제 도구 smoke | **PASS**: discovery→lookup_nonce→`ENTRY-8621` | [benchmark-smoke.json](phase04-evidence/benchmark-smoke.json) |
| static/runtime | 2,901 Core 파일 일치, manifest·Overlay·provider VERIFIED | static-runtime-audit.json |

S01의 모델 실패를 숨기지 않는다. 설치 catalog 선택 자체는 실제 설치 경로 조회와 deterministic 회귀에서 통과했다. 추가 자연어 읽기 요청을 모델이 수행하지 못한 문제이며 이를 강제 실행으로 보완하지 않았다.

Phase 03의 279개 결과를 이번에 실행했다고 계산하지 않았다. Native/MCP 승인, 세션·취소, Artifact/첨부, 학습 기록의 기존 계약은 관련 소스 경계를 검토하고 이전 결과를 참조했다. 최종 변경에 영향받은 Skill/context/Core/benchmark 계약만 재실행했다. 전체 저장소 회귀·공식 벤치마크는 실행하지 않았다.

## 미검증 사항

- 실제 웹 검색 서비스의 최신성, 실제 메일 발송/provider 완료 영수증, 사용자 설치 MCP 전체.
- PDF 생성 도구의 **실모델 선택→export end-to-end**. fixture 준비에서 제품 PDF 생성은 성공했지만 이것을 T09 성공으로 간주하지 않았다.
- 실제 GUI 첨부 picker/승인창/음성/취소 UX와 모든 사용자 workspace.
- 장기 세션 전체, context 한계 재탐색, 학습 데이터셋 생성·학습 후 품질.
- 모든 upstream CLI/Gateway plugin 및 외부 Skill 내부의 규칙.

새 의존성, 다른 추론 모델, 학습, 실제 사용자 메일·문서 변경, 실패 시나리오의 성능 목적 반복은 수행하지 않았다. runtime 관리 설정·문서 변경은 06 보고서에 별도로 기록했다.
