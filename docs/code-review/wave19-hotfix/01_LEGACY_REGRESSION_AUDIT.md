# Wave 1.9 Hotfix Phase 01 — Legacy & Regression Audit

조사일: 2026-12-02 (Asia/Seoul). 기준 HEAD: `c75b75cdeb497429224457488ec5044b5eaa5832`.

## 결론

**실습 전용 PDF 자동 실행 경로의 재도입이 확인됐다.** 현재 MainWindow는 사용자의 React 프로젝트 구현 요청을 모델 추론 전에 가로채고, `프로그램 N-M`/`N-M` 라벨과 `.py` 출력을 가정하는 파서로 보낸다. 해당 라벨이 없는 실제 `13. 리액트2.pdf`는 코드가 추출되어도 파일 0개로 끝난다. 실패 후 일반 에이전트 경로로 복귀하지 않는다.

원본은 71쪽, 1,311,616 bytes이며 71쪽 모두 텍스트와 이미지가 있다. 로컬 범용 추출은 71쪽 모두 `hybrid`, 오류 0개, 123,232자를 반환했다. 그 결과를 기존 파서에 전달하면 프로그램 0개, 저장 0개, 사용자와 동일한 오류 문구가 나온다. 모델 능력 부족이나 문서 전체가 읽히지 않는 문제로 분류할 근거가 없다. 구체적 측정은 [문서 감사](02_DOCUMENT_INTELLIGENCE_AUDIT.md)에 기록했다.

이번 작업은 **조사·계획만** 수행했다. 제품/테스트/설정/학습 모델/공식 벤치마크 결과는 수정하지 않았다. 사용자 자료는 읽기만 했고 생성 실험은 임시 디렉터리와 mock에서만 실행했다.

## 조사 경계와 증거 등급

- `VERIFIED`: 현 소스·Git 객체·직접 실행 결과로 확인.
- `STATIC`: 호출자·등록·분기·동적 import를 소스로 확인. 실제 UI 사고나 외부 서비스 동작까지 재현했다는 뜻은 아니다.
- `HISTORICAL`: 기존 보고서의 당시 결과. 현재 PASS로 재사용하지 않는다.
- `UNVERIFIED`: 현 실행 프로세스 내부 상태, 외부 호출자 또는 후속 실사용 검증이 필요하다.

시작부터 실행 히스토리 V2 관련 tracked 변경 19개 및 신규 파일들이 있었다. 특히 `runtime.py`, `_sidecar_main.py`, `main_window.py`, `execution_history.py`, provider clients는 dirty 상태다. HEAD와 작업 트리를 구분했다. MainWindow의 기존 diff는 routine recorder와 종료 시 history.close 변경이며 lab 회귀를 새로 만든 변경이 아니다. 조사 중 같은 디렉터리 아래 다른 작업의 `phase-01/` 실험 자료도 나타났다. 이 보고서 4개와 그 실험은 별개이며 해당 자료를 변경하거나 실행하지 않았다.

최종 SHA 비교에서 시작 기준선 31개 파일 중 `_sidecar_main.py`, `ollama_client.py`가 다른 작업에 의해 변경된 것을 관찰했다. 이후 `iris/benchmark/agent_worker.py`, `providers.py`, `tests/test_wave19_hotfix_phase01.py` 및 타 작업 보고서도 추가/변경됐다. 이 감사가 작성한 파일은 이 디렉터리 루트의 01–04 보고서뿐이다. 전체 작업 트리가 시작부터 불변이었다고 주장하지 않는다. PDF intercept 정의·호출 위치는 변하지 않았으며 core/context pytest를 다시 확인했다. 최종 실행 시점·hash는 테스트 보고서 말미에 기록한다.

## Git 회귀 이력 — VERIFIED

| 커밋 | 확인한 변경 | 현 HEAD 조상 | MainWindow의 `_try_local_lab_dump` 문자열 수 |
|---|---|---|---:|
| `b3064ad725b9d68430c83b5d3aa95683f6cfda6d` | `lab_script_dump` 파서와 검사 추가 | 예 | 0 |
| `3430dd405beb199aa493602b360049a3df053e00` | AttachmentWorker 앞 자동 intercept 추가 | 예 | 2 |
| `d325d2f42a5b4a288b2a9e99889e1f05aaab9fe5` | 자동 intercept/콜백 제거, 페이지 범위 추출 및 제거 assertion 추가 | 예 | 0 |
| `2f6808eff1062eb07e92831a8a925ac001024639` | MainWindow에 102줄 재추가, 구 memory nudge·tool 등록도 다시 추가 | 예 | 2 |
| `c75b75cdeb497429224457488ec5044b5eaa5832` | 현 HEAD에서도 재도입 경로 존속 | 기준 | 2 |

`2f6808e` 메시지는 `(cherry picked from commit fc98638c6aa17ffa9810346dd2b18e239e2fa9e8)`를 명시한다. 따라서 정확한 cherry-pick 원본은 `fc98638…`이며 `3430dd4`를 직접 cherry-pick했다고 표현하면 부정확하다. 같은 자동 실행 변경 계열이다. 제거 커밋의 commit date는 11월 24일 14:27 KST, 재도입은 같은 날 19:29 KST다. 재도입 커밋의 author date는 11월 3일이므로 시간순 분석에 author date만 사용하면 안 된다.

`git blame HEAD -- iris/ui/window/main_window.py`에서 정의 4959–4966과 호출 5306–5307은 모두 `2f6808ef`다. 재도입 커밋은 `_check_lab_script_dump.py`를 수정하지 않았다. 즉 **제거 계약은 남았으나 그것과 모순되는 구현이 들어왔다.** 당시 CI 실행 여부/머지 승인 이유까지 증명하는 로그는 확보하지 못했다.

재현 명령:

```powershell
git log --all --oneline -S '_try_local_lab_dump' -- iris/ui/window/main_window.py
git show --stat d325d2f
git show --stat 2f6808e
git blame -L 4959,4966 HEAD -- iris/ui/window/main_window.py
git blame -L 5306,5307 HEAD -- iris/ui/window/main_window.py
python -X utf8 -B -m iris.ui._check_lab_script_dump
```

마지막 명령은 line 93 `main_window must not call/define _try_local_lab_dump (tool path only)`에서 exit 1. 실패를 고치거나 테스트를 삭제하지 않고 Phase 02의 red 기준선으로 보존했다.

## 현재 실제 실행 환경

`psutil`과 Windows 프로세스 정보를 읽기만 했다.

| 대상 | 관찰 |
|---|---|
| Desktop PID 51344 | Python 3.13 `pythonw.exe -m iris`; cwd는 이 저장소; 시작 2026-12-02 14:43:55 KST |
| Sidecar PID 50432 / 45520 | Owned slot `iris-agent.slot-fe0b0ccff366459b/venv/Scripts/python.exe`가 이 저장소의 `iris/engine/_sidecar_main.py` 실행; Windows venv launcher/실제 interpreter 과정으로 보이며 두 독립 모델 턴이라는 증거는 아님 |
| Sidecar 시작 | 14:44:10 KST |
| 이후 소스 mtime | MainWindow 14:56:38, sidecar 15:18:47 KST. 프로세스 시작 이후 파일 변경 |
| `REVISION` | `ca6a06f3785b8b629972f1ed57ee442615dc3953`; HEAD와 다름. 이 파일만으로 live 버전을 증명할 수 없음 |
| 관련 로컬 episode | `conv:413`, 기록 #1972–#1976, 요약 모델 Nemotron 3 Ultra 550B A55B, 동일 PDF 라벨 오류 요약. 이 모델은 **요약 모델 필드**이며 실패 턴의 실제 inference 호출 증거가 아님 |
| live memory | `~/.iris-light/agent/memories/MEMORY.md:50`에 실습은 `content.dump_lab_scripts`를 사용하라는 15h 지시가 실제 존재 |

**판정:** 실행 경로가 이 저장소를 가리킨다는 점은 VERIFIED. 실행 중 메모리의 전체 모듈과 현재 소스의 바이트 일치는 UNVERIFIED. 앱 재시작·프로세스 주입·live 설정 변경은 하지 않았다. 원래 실패 턴의 네트워크 trace가 없으므로 “모든 모델 API 호출이 0회였다”는 역사적 사실은 확정하지 않는다. 일반 에이전트 추론이 우회되는 것은 소스로 확정하며 OCR 실패 시 별도 Vision 호출은 가능하다.

## 발견 목록

P0: 이번 조사에서 확인된 항목 없음. 이는 전체 제품의 안전성 보증이 아니다.

| ID / 우선순위 | 파일·함수 및 코드 증거 | 원인·이력 | 영향 | 권장 조치 |
|---|---|---|---|---|
| L01 / P1 | `main_window.py:_execute_user_turn_body:5306`, `_try_local_lab_dump:4959`; AttachmentWorker보다 선행, True면 return | `2f6808e`가 `d325d2f` 제거를 되돌림 | 실습+생성/모두 및 존재하는 PDF 조건의 Chat/IDE 요청. 일반 도구 선택·구현·검증이 시작되지 않음 | Phase 02에서 자동 경로 제거, 정상 첨부→agent 경로를 행동 테스트로 고정 |
| L02 / P1 | `lab_script_dump.py:_LABEL_RE:16`, `filename_for_label:143`, `dump_lab_scripts:287`; Worker 기본 `out_subdir='labs'` | 원래 Python 강의 라벨용 구현을 범용 실습으로 사용 | React/TS/CSS 출력 불가, 사용자 폴더명 미반영, `pdfs[0]`만 처리, 동일 라벨은 `by_name` 마지막 항목으로 대체 | 실습 전용 파서를 확장하지 말고 범용 문서 evidence→계획→기존 파일 도구로 구현 |
| L03 / P1 | `main_window.py:4984–5008`은 `is_local_document_vision` 검사 없이 callback 제공. 일반 경로는 5336에서 검사 | 재도입 경로가 후속 문서 경계 강화에서 누락 | OCR 실패 시 설정된 외부 endpoint로 이미지 전송 가능한 분기. 실제 원본 로컬 측정에서는 Vision 사용 0 | 자동 경로 제거. 남는 문서 경로에는 기존 로컬 검사 회귀 테스트. 외부 전송 발생 사실과 구분 |
| L04 / P1 | `_lab_dump_worker`는 슬롯 worker가 아님; `_cancel_current_turn:6182`는 `_chat_worker`, `_closing_workers:11950` 목록에 LabDumpWorker 없음; Worker 취소 확인은 dump 이후 | 오래된 전역 worker 수명 관리가 슬롯·취소 체계에 통합되지 않음 | 중지 후 쓰기 가능, 창 종료 시 스레드 수명 위험, 대화 전환 후 `_on_lab_dump_ok/err`가 현재 UI/history에 응답할 위험 | 자동 worker/콜백 제거. 기존 공통 worker의 취소·소유권 계약 유지. 실제 crash 재현은 하지 않음 |
| L05 / P1 | `wiki.py:522–526`은 errors/count와 무관하게 `ok_result`; Worker도 오류 result를 `finished_ok`로 전달 | 결과 구조와 작업 성공의 의미 혼동. tool은 b3064ad/3430dd4 계열, 현 연결은 후속 통합에도 잔존 | 자동 경로만 제거해도 모델이 15h 지시로 같은 도구를 선택하면 실패 지속/성공 오판 | Phase 03에서 모델 표면·등록·지시의 실습 전용 의존 제거. 전환 기간 명시적 실패/부분 결과 계약 필요 |
| L06 / P1 | `_check_lab_script_dump.py:90–98`; pytest 수집 0, core smoke 5개 목록에 없음, tracked CI workflow 없음 | 독립 main 검사와 기본 테스트 실행기 분리 | core 검사 PASS와 실제 red 계약이 공존 | Phase 02에서 기본 pytest에 금지 경로/일반 경로 검사를 연결; Phase 04 runner 목록 명시 |
| L07 / P2 | `iris_agent_memory_nudge.py:64,186`; live MEMORY:50; SpeakGrant:1784, catalog, Wiki registry | 도구가 Python 라벨 제한을 명세하지 않으며 live 지시까지 배포됨 | 자동 경로 제거 이후에도 범용 PDF를 같은 도구로 유도 | 배포 원본→버전/동기화→live 상태 검증을 하나의 변경 범위로 관리; 사용자 학습 데이터 직접 일괄 수정 금지 |
| L08 / P2 | `wiki_turn.py:17`은 True; MainWindow:5231이 agent 앞에서 raw import; memory nudge:56은 `no keyword shortcut` | 별도 Wiki 원본 보존 의도. `4e50f7c` 계열의 명시적 예외이며 lab과 같은 재도입으로 단정 불가 | 문서 저장 요청에 두 경로, 시스템 지시와 실제 우선순위 불일치 | 우선 설명·계약을 실제 동작과 맞추기. 원본 복사 보장 유지, Wiki 전체 재설계는 제외 |
| L09 / P2 | `ChatPanel:1430,1563–1589`는 hidden `_log`와 H1 동시 보유; 2606에 dead path 주석 | H1 이관 뒤 helper/오류 상세 호환 잔존 | UI 테스트가 숨은 위젯만 검사하면 false confidence | 오류 상세/clipboard 등 남은 참조별 이관 후 삭제 판단. `_log` 문자열만 보고 일괄 제거 금지 |
| L10 / P2 | `calendar_agent.py:18,59,63`, `email_client.py:633` 구 prompt/tag helper | 현재 검색 범위에서 제품 호출자는 찾지 못함. 반면 calendar `normalize_start_at`는 MainWindow 및 workspace 액션에서 사용 | 레거시 helper 검사가 현재 calendar/email 도구를 보장하지 않음 | 함수 단위 조사·테스트 분리. 모듈 전체 제거 금지, 외부 호출 계약 확인 후 RETIRE |
| L11 / P2 | `integrations/hermes-skills/iris-control/iris-wiki/SKILL.md:30`은 첨부 절대 경로가 메시지에 나타난다고 지시; attachment payload는 path 제거 | 소스 skill 문구가 첨부 ID 계약에 미동기화 (`d6d4b87` 계열) | 첨부 ID 대신 원본 경로 추측 유도 | 기존 ID/relative_path 지원 action에 맞춰 문구 수정. `wiki.import_content` 입력 지원도 함께 검증 |
| L12 / P2 | `content_extract.py:855–871` char limit과 page_status는 다른 의미; 3쪽 fixture를 100자로 제한해도 상태는 모두 text | 추출 성공 상태와 모델에 실제 전달된 본문 범위 구분 부족 | all-read 판정/코드 누락. 이미 `truncated/incomplete`는 true이므로 무표시 잘림은 아님 | 페이지 단위 재조회·전달 범위 증거·완료 판정 강화. 상한 전면 제거 금지 |

L03/L04는 코드 경계 차이와 mock 관찰로 확인한 **가능한 위험**이다. 원본의 외부 유출·실제 종료 충돌을 관찰한 것으로 쓰지 않는다.

## 제품 영역별 현재 경로 및 유지 판정

| 영역 | 조사한 활성 경로·중복 여부 | 판정/검증 한계 |
|---|---|---|
| Chat / IRIS Agent | MainWindow → AttachmentWorker → `_commit_recorded_user_turn_bound` → IrisAgentChatWorker → Engine/InternalSidecar → Owned AIAgent | 일반 경로 유지; lab 우회만 확인된 회귀. provider 선택 전에 wiki/pinned/offline skill 등 별도 단축 경로도 있음 |
| IDE / 프로젝트 | `control_bindings._register_actions` → project/ide/local_files/shell handlers → 기존 project_ops/IDE bridge | 파일/쉘 alias와 UI bridge는 필요 계약. project.run/terminal mirror fallback을 단순 중복으로 제거하지 않음. React 실제 build는 이번 범위 아님 |
| Browser | `browser.py:_handle` → BrowserSession/registry → WebEngine driver; `pack_hermes_result`는 결과 변환 이름 | Hermes란 이름은 제거 근거 아님. registry uniqueness 및 parser 검사 PASS. 실제 웹 조작 미실행 |
| Wiki / Knowledge | ID 문서 추출·Wiki import 도구와 local raw-save shortcut 공존 | L08/L11. 원본 보존 테스트를 유지. 과거 “모든 키워드 우회 제거” 주장과 다름 |
| Email / Calendar | 등록된 email/workspace/calendar actions, 실제 mail client 및 calendar storage 사용 | 읽기 paging 검사 PASS. 발송/계정/일정 변경 미실행. L10의 구 helper와 실제 normalization을 구분 |
| Attachment / Document | store 권한/소유권 → 범용 추출, OCR/Vision → manifest; 별도 lab path | 문서 감사 참조. 71쪽 실제 원본으로 일반 추출과 라벨 파서 차이 확인 |
| Registry / Gateway | SpeakTools bindings → Control ActionRegistry; NativeGateway는 opt-in HTTP 입구 | catalog 185행 이름 중복 0. aliases/검색·describe·call은 같은 action으로 연결되며 별도 executor 증거 아님 |
| 공통 런타임 | `_install_iris_engine_tools`가 Core tool dispatcher를 교체, 원래 registry는 `_guard_hermes_registry_dispatch`로 차단 | no-gateway-spawn, native-tool blocked, core turn pipe 검사 PASS. vendor Core 자체 삭제 금지 |
| 상태 / 히스토리 | 슬롯별 turn dispatcher, 완료 evidence, ExecutionHistory; 진행 중 V2 저장 변경 | lab 경로가 이 관리에서 벗어남. V2는 타 작업 소유이며 별도 검증 결과를 현재 PASS로 대체하지 않음 |
| Provider / context | 선택된 target → Owned provider / sidecar context preparation; 별도 summary·title worker의 collect_reply | summary/title용 직접 client를 중복 agent로 오인하지 않음. context budget 및 worker routing 검사 PASS |

## 유지해야 하는 호환성

- `iris/engine/agent_entry.py`의 `run_agent.AIAgent`, 설치된 Owned Core의 `model_tools`, `tools.registry`, `tools.mcp_tool_agent` 동적 import는 실제 sidecar가 사용한다.
- `iris_agent_cli`/`hermes_cli` 호환 entry, vendor PIN/manifest/license, 설치·복구 경로는 유지한다. 설치 재검증 없이 물리 삭제할 대상이 아니다.
- `agent_runtime.ensure_iris_agent_runtime(start_gateway=False)`가 기본이며 외부 Hermes gateway opt-in 진단 분기는 남아 있다. NativeGateway와 같은 기능으로 취급하지 않는다.
- `iris.tools.*` seed registry와 absorbed model aliases는 실제 Control 호출로 연결되는 호환 표면이다. 이름의 수를 executor의 수로 세지 않는다.
- source/path/url 문서 입력과 attachment_id/relative_path 계약, 고유 filename 참조 및 모호한 filename 거절, 범위/권한 검사 유지.
- `calendar_agent.normalize_start_at`, Wiki 원본 보존, history/turn 소유권과 사용자 승인 경계 유지.

## 검증·남은 사항

직접 실행: pytest **110 passed + 5 subtests**, 문서/캐시 및 core 독립 검사 **5 PASS**, lab 제거 계약 **1 FAIL(회귀 재현)**, lab 파일 pytest collection **0개(exit 5)**. 개별 명령과 판정은 [테스트 목록](03_TEST_INVENTORY.md).

미확인: live 프로세스의 loaded-source hash, 과거 실패 턴의 API 호출 trace, 외부 `content.dump_lab_scripts` 소비자, 모든 GUI/확장/학습 스킬의 동적 참조, React 산출물의 build 및 요구 전체 충족. 공식 벤치마크 전체/모델 학습·양자화/설치/고유 실행·학습 프로토콜은 실행 또는 변경하지 않았다.

최종 감사 결과는 수정 완료가 아니다. 구현 우선순위와 단계별 red→green 계약은 [Phase 02–04 계획](04_IMPLEMENTATION_PLAN.md)에 고정한다.
