# Wave 1.9 Hotfix Phase 01 — Document Intelligence Audit

기준: 2026-12-02 KST, HEAD `c75b75c` 및 기존 dirty 작업 트리. 제품 수정 없음.

## 첨부에서 추론까지

```mermaid
flowchart TD
  A[MainWindow 사용자 턴] --> B{local wiki / pinned / offline skill 등의 선행 조건}
  B -->|일반 요청| C[모델 선택 및 로그인 검사]
  C --> D{PDF 파일 존재 + lab intent}
  D -->|현재 회귀 경로| E[LabDumpWorker: 첫 PDF / 기본 labs]
  E --> F[read_pdf_pages → 라벨 파서 → .py 쓰기]
  F --> G[성공 또는 오류 메시지 후 턴 종료]
  D -->|아니오| H[AttachmentWorker → AttachmentStore]
  H --> I[본문 + attachment_id + page_status]
  I --> J[추론 메시지 → IrisAgentChatWorker → Engine / Sidecar]
  J --> K[Owned Core 모델 도구 선택]
  K --> L[SpeakTools → Control ActionRegistry]
  L --> M[content.extract / vision.analyze_attachment / 프로젝트 도구]
  M --> J
```

핵심 근거는 `main_window.py:5306`의 return과 `5310–5351`의 일반 worker 연결이다. lab 성공·실패 콜백 `5022–5055` 어디에도 `_continue_user_turn` 재진입이 없다. 정상 일반 경로도 첨부 처리 자체가 실패하거나 본문이 전혀 없으면 `5353–5357`, `5391–5401`에서 종료한다. 경로·권한 오류와 읽을 수 있는 미추출 첨부를 구별할 후속 recovery 계약이 필요하다. 명시적 `page_from=… page_to=…` 요청은 Store:489–509에서 deferred 안내 본문을 넣으므로 이 empty-body 조건에 곧바로 걸린다고 주장하면 안 된다.

## 전용 경로의 실제 조건과 손실

| 항목 | 현 동작과 근거 |
|---|---|
| intent | `is_lab_dump_intent:105`는 PDF 목록과 실습/프로그램/lab/script 단서, 생성 또는 모두 단서를 검사. 원문 요청은 True. 위키·PDF 저장 단서는 제외 |
| PDF 선택 | `pdf_paths_from`은 존재하는 `.pdf` 경로만 인정하고 정규화. MainWindow는 `pdfs[0]`만 전달. `@` 참조/이전 턴 store와 일반 경로의 조건도 다름 |
| 실행 전 차단 | 모델 미선택/클라우드 로그인 차단 → 앞에서 종료. project root 없음 또는 전역 lab worker 실행 중 → lab 경로 안에서 종료 |
| 이름·언어 | `_LABEL_RE`는 단독 숫자-숫자(선택적 프로그램/.py)만 매칭. `filename_for_label`은 `.py` 고정. 코드 의미·파일 언어를 판단하지 않음 |
| 폴더명 | Worker에는 `query`가 저장되지만 dump에는 전달하지 않음. MainWindow가 out_subdir를 주지 않아 `labs` 고정. 사용자 `리엑트2실습` 반영 안 됨 |
| 범위 | lab 기본 200쪽, 20 MiB. 지정 범위 도구의 page_from/page_to를 노출하지 않음 |
| 본문 분할 | 다음 라벨까지 전체 텍스트를 코드로 취급. 같은 파일명은 dict에 마지막 프로그램만 남음. 경계 내 설명문·여러 페이지 코드·실습 단계 구분 검증 없음 |
| 실패 정보 | generic `page_status`, `incomplete`, OCR 오류 정보를 `extract_pdf_page_texts`가 버림. `truncated_pages`는 총쪽수>limit만 반영 |
| 성공 판정 | Worker는 `had_errors=True`도 `finished_ok`. tool handler도 `count=0/errors!=[]`에 `ok=true,status=success` 반환. mock 실행으로 확인 |
| 복구 | 라벨 없음·일부 실패에서 일반 agent fallback 없음. 첨부 store 등록/지속화보다 앞서 돌아 다음 턴의 ID 기반 복구도 약해짐 |
| 취소·소유권 | Worker가 dump가 끝난 뒤에만 interruption 검사. 일반 slot/close 목록에 없음. global `_lab_dump_worker`, 콜백에 owning slot 검사 없음 |
| Vision | 일반 AttachmentWorker는 `is_local_document_vision` 통과한 callback만 받음. 자동 lab은 모델이 있으면 무조건 callback 제공. 실제 함수 AST를 실행하고 worker만 stub한 확인에서 외부 endpoint spec에도 callable 전달 |

## `content.dump_lab_scripts`의 표면

- 구현: `iris/knowledge/lab_script_dump.py:261`.
- 자동 호출: `iris/ui/workers/lab_dump_worker.py:36` ← `MainWindow:5003`.
- 등록 및 handler: `iris/ui/control_actions/wiki.py:481,905`.
- 모델용 grant: `iris/infrastructure/speak_capability.py:1783`.
- catalog snapshot: `iris/ui/control_actions/action_catalog.json` (중복 이름 없음).
- 추천 지시: `iris/system/iris_agent_memory_nudge.py:64`, live `memories/MEMORY.md:50`.

등록 문구는 “lecture PDF의 실습 스크립트 생성”이라고만 하며 Python 라벨 전용이라는 제한을 알리지 않는다. tool handler의 ID 입력은 `_checked_content_source`의 대화·workspace·principal 검사를 거친다. `by_attachment=True`이면 로컬 Vision 제한 및 오류 경로 가리기가 적용되지만 자동 경로는 이 handler를 통과하지 않는다. path 입력 호환 경로는 다른 정책이므로 ID 경로와 같은 보장을 자동으로 부여하면 안 된다.

## 범용 문서 추출의 현재 보장

| 층 | 현 구현 | 감사 결과 |
|---|---|---|
| 읽기 | `content_extract.read_pdf_pages:410`는 1-based inclusive 구간, invalid 범위 거절, 최대 문서 4,000쪽, cancellation 전달 | 페이지 87 단독 조회와 범위 오류 검사 PASS |
| 텍스트·혼합 | 텍스트만 있는 페이지는 layer 사용. 이미지가 있으면 layer 길이와 무관하게 OCR 시도 | 과거 “텍스트 40자면 이미지 무시” 설명은 현재에 적용되지 않음. 실제 원본 모두 hybrid |
| OCR | 설치된 Tesseract/kor+eng·kor·eng, timeout/취소 및 오류 코드; 다운로드/설치하지 않음 | 실제 한국어/영어 scan 및 mixed PDF pytest PASS |
| Vision | OCR 부족 때 callback, 기본 cap 4쪽. `vision_all`은 cap 완화이며 우수한 OCR 이후 강제 Vision이라는 뜻 아님 | 일반 자동 첨부는 로컬 endpoint 검사. 이 조사에서는 callback 없음/네트워크 호출 없음 |
| fallback | PyMuPDF unavailable/읽기 실패 시 pypdf 호환; 이미지 렌더링 불가 상태 명시 | 유지. 설치 변경은 조사 제외 |
| 오류 manifest | `text/ocr/hybrid/vision/empty/failed/unread`, error_code, total_pages, incomplete | payload compact는 알려진 오류 코드를 유지. 일부 오류는 전체 예외에 manifest 포함 |
| 첨부 컨텍스트 | 총 본문 24,000자, 최대 50 파일, PDF 초기 200쪽; 본문과 metadata를 분리하고 untrusted input으로 포장 | “초기 첨부 본문=문서 전체”가 아님. query chunk selection을 완료 검증 근거로 쓰면 안 됨 |
| 도구 추출 | `extract_from_source` 기본 80,000자, `content.extract`는 page_from/page_to 전달 | 원본 generic 123,232자는 기본 단일 도구 반환 상한 초과. 페이지별 재조회 필요 |
| 권한·참조 | Store UUID + folder relative_path; conversation/workspace/principal 검증, symlink/탈출 검사; unique basename 호환, duplicate 거절 | `_check_pdf_page_range`, attachment store tests PASS. ID 혼동이 모두 미해결이라는 과거 주장은 부정확 |
| 캐시 | Store namespace, 파일 stat/추출 옵션/engine fingerprint로 key; LRU 32, spill 64 MiB; 첨부 제거/clear/변경 때 무효화; Vision 경로는 캐시 제외 | `_check_extraction_cache` PASS. generic attachment `_extract_pdf`와 lab은 직접 read_pdf_pages를 불러 이 도구 memo를 공유하지 않음 |

캐시는 모델이 해당 쪽을 실제로 읽었다는 증거가 아니다. 현재 `page_status.chars/kind`는 **추출 결과**이며 모델에 전달된 부분의 완전성을 보장하지 않는다. synthetic 3쪽 PDF를 char_limit=100으로 조회했을 때 세 쪽 모두 `text`지만 3쪽 본문은 없고 `truncated=true,incomplete=true`였다. 오류 은폐는 아니나 “모든 쪽을 구현” 완료 검증에는 전달·재조회 구간을 별도로 고려해야 한다.

## 원본 측정 — VERIFIED

원본 위치: 사용자의 Desktop 아래 `동양미래대학교 2학년 2학기/프론트앤드 프로그래밍/13. 리액트2.pdf`. 저장소/보고서에 PDF 사본이나 전체 추출 본문은 넣지 않았다.

| 측정 | 결과 |
|---|---|
| SHA-256 (전/후 동일) | `a3084dbf4c515470b0fc3a15f5e90cba522c950c57dd8733dc716262da825d78` |
| 크기 / 총쪽수 | 1,311,616 bytes / 71쪽 |
| 텍스트 layer | 71/71쪽, 합계 56,047자 |
| 이미지 객체 존재 | 71/71쪽. 객체 존재는 코드 전체가 이미지라는 뜻이 아님 |
| 코드 토큰 존재 | import/const/export/function 중 하나가 있는 layer 39쪽. CSS/JSX-only 페이지는 이 개수에서 빠질 수 있음 |
| 라벨 파서 layer 결과 | `_LABEL_RE` 0, `parse_lab_programs` 0 |
| 범용 실제 전체 추출 | `read_pdf_pages` 63.04초, 123,232자, hybrid 71, error pages 0, incomplete false, OCR true, Vision false |
| 코드·파일명 표식 | `TodoList.tsx`, `TodoItem.tsx`, `TodoModal.tsx`, `useState`, import, export 모두 확인 |
| 같은 추출을 lab에 투입 | programs=0, written=[], errors=[라벨 없음], truncated_pages=false, 임시 출력 파일=0 |
| 사용자 응답 일치 | `저장한 실습 스크립트가 없습니다.\n\n오류:\n- PDF에서 실습 프로그램 라벨을 찾지 못했습니다.` |

비교 방법: 실제 원본을 한 번 전체 OCR하고, 그 반환 dict를 `patch('iris.knowledge.lab_script_dump.read_pdf_pages', return_value=data)`로 동일 파서 입력에 재사용했다. dump 결과의 parsing/writing/reply 코드는 원래 구현이다. 이는 두 번 독립 OCR한 측정이나 live GUI 완주가 아니다. 임시 project root를 사용했고 라벨 0이라 쓰기는 발생하지 않았다.

본문에서 여러 번 같은 파일의 **점진적 수정 단계**가 나온다. 예: TodoList p7,9,14,16,19,21,23,24,27,29–…; App.tsx p10/13; CSS p8/22/48; TodoItem p58–59; TodoModal p62–64; 마지막 통합 TodoList p68–70. `TodoIModal.tsx`/`TodoIItem.tsx` 같은 서로 다른 표기도 layer에 있어 그대로 파일명으로 쓰면 안 된다. 페이지별 표는 아래 부록에 둔다.

코드 추출 가능은 확인했지만, OCR의 문자·따옴표·들여쓰기 정확성, 모든 단계의 실행 가능한 프로젝트 통합 및 build는 UNVERIFIED다. layer+OCR 중복으로 길이가 증가하므로 무조건 전체 컨텍스트 삽입은 해결책이 아니다.

## 2,000자 잘림 개선과의 관계

세 가지를 분리해야 한다.

1. 모델 tool transport: `engine/runtime.py:988–993`은 result를 그대로 encode하고 `_sidecar_main.py:376`은 JSON 전체를 반환한다. 이 경로에서 공통 2,000자 절단은 확인되지 않았다.
2. 추론 context: sidecar `_compact_prior_tool_results`(조사 시작 시 711행, 동시 작업 후 713행)는 budget 초과 시 이전 도구 결과를 명시적 omission으로 바꿀 수 있다. 마지막 tool과 성공한 scoped read를 제외한다. 문서 24k/80k cap과도 다른 계약이다.
3. 기록·표시: HEAD의 구 ExecutionHistory와 진행 중 V2 저장 방식은 다르다. 현재 작업 트리 V2는 full sanitized payload/artifact와 2,000자 preview를 분리한다. `activity_privacy`의 UI 2,000자, email 구 context builder의 2,000자는 또 다른 제한이다.

따라서 PDF hotfix에서 V2 저장 변경을 되돌리거나 모든 2,000 상수를 삭제하면 안 된다. Phase 03/04는 긴 문서 tool 결과가 **추론 전달·저장 원문·UI preview 각각**에서 어떤 길이와 incomplete 표시를 갖는지, 기록 ON/OFF가 provider 입력을 바꾸지 않는지 기존 V2 담당 변경과 합쳐 검증한다. 이 감사는 V2 전체를 재검증하지 않았다.

## 과거 문서와 현재의 차이

- 2026-11-17 PDF 실패 보고서는 `컴퓨터비전_08_백찬은.pdf` 45쪽 대상이다. React 71쪽 원본의 증거로 대체할 수 없다. 그 문서의 lab 전용 파서 확장/앱 shortcut 권고는 이번 범용 처리 목표와 맞지 않는다.
- Wave17 문서의 ID/페이지 상태/로컬 Vision 계약은 일반 처리 경로에 존재한다. 자동 lab 회귀 경로에는 적용되지 않는 부분이 있다.
- Wave17 compatibility 표의 실습 handler 중복 통합은 현 catalog 185 unique 및 단일 handler와 양립한다. 현재 문제는 같은 이름 중복 등록이 아니라 자동 경로와 tool 경로의 이중 실행 표면이다.
- 당시 “semantic cache 잔여”, “scroll/typography가 `_log` 기반” 기록은 현 코드와 다르다. 캐시가 구현됐고 두 테스트는 H1 DOM을 사용한다. 과거 잔여 목록을 현재 결함으로 복사하지 않았다.

## 후속 요구

정상 agent가 문서 manifest와 사용자 지정 폴더/언어를 받아, 필요한 페이지를 순서대로 읽고, 파일별 구현 및 검증을 수행해야 한다. 새로운 전용 강의 파서·OCR dependency·실행 프로필은 만들지 않는다. 라벨이 없는 문서, 이미지 코드, 긴 문서, 여러 첨부, 취소 및 부분 실패를 공통 계약으로 검증한다. 구체적 단계와 제외 범위는 [구현 계획](04_IMPLEMENTATION_PLAN.md).

## 부록: 페이지별 원본 layer 관찰

아래 표의 파일명은 텍스트 정규식 관찰값이며 정답 파일 계획이 아니다. 모든 페이지의 legacy label match는 0이다. 코드 열은 import/const/export/function 토큰의 관찰 여부다.

| 쪽 | layer 문자 | 이미지 객체 | 코드 토큰 | 관찰 파일명 |
|---:|---:|---:|---|---|
| 1 | 16 | 3 | - | - |
| 2 | 478 | 3 | - | App.tsx, TodoList.tsx, main.tsx |
| 3 | 329 | 3 | - | - |
| 4 | 366 | 3 | - | package.json, settings.json |
| 5 | 160 | 3 | - | Node.js, tsconfig.app.json, tsconfig.node.json |
| 6 | 84 | 3 | - | - |
| 7 | 672 | 2 | 있음 | TodoList.tsx, src/TodoList.tsx |
| 8 | 310 | 1 | - | App.css, index.css, src/App.css |
| 9 | 406 | 1 | 있음 | App.css, src/TodoList.tsx |
| 10 | 469 | 3 | 있음 | App.tsx, TodoList.tsx, src/App.tsx |
| 11 | 390 | 1 | - | App.tsx |
| 12 | 453 | 3 | - | - |
| 13 | 511 | 2 | 있음 | src/App.tsx |
| 14 | 639 | 1 | 있음 | App.css, src/TodoList.tsx |
| 15 | 543 | 1 | 있음 | - |
| 16 | 848 | 2 | 있음 | App.css, src/TodoList.tsx |
| 17 | 374 | 3 | - | - |
| 18 | 362 | 1 | - | - |
| 19 | 631 | 2 | 있음 | App.css, src/TodoList.tsx |
| 20 | 384 | 2 | - | - |
| 21 | 697 | 1 | 있음 | App.css, src/TodoList.tsx |
| 22 | 630 | 1 | - | src/App.css |
| 23 | 723 | 2 | 있음 | App.css, src/TodoList.tsx |
| 24 | 1060 | 1 | 있음 | App.css, src/TodoList.tsx |
| 25 | 200 | 4 | - | - |
| 26 | 281 | 2 | - | - |
| 27 | 1425 | 1 | 있음 | src/TodoList.tsx |
| 28 | 358 | 3 | - | - |
| 29 | 720 | 2 | 있음 | src/TodoList.tsx |
| 30 | 468 | 3 | - | src/TodoList.tsx |
| 31 | 759 | 2 | 있음 | src/TodoList.tsx |
| 32 | 1257 | 3 | 있음 | src/TodoList.tsx |
| 33 | 493 | 7 | - | - |
| 34 | 613 | 2 | - | src/TodoList.tsx |
| 35 | 1039 | 1 | - | - |
| 36 | 973 | 1 | 있음 | App.tsx, bootstrap.bundle.min.js, bootstrap.min.css, index.css, src/Main.tsx |
| 37 | 1040 | 2 | - | TodoList.tsx, src/TodoList.tsx |
| 38 | 599 | 1 | - | - |
| 39 | 746 | 1 | - | App.css, index.css, src/App.css, src/index.css |
| 40 | 1777 | 1 | 있음 | App.css, src/TodoList.tsx |
| 41 | 1064 | 2 | 있음 | src/TodoList.tsx |
| 42 | 360 | 2 | - | - |
| 43 | 1430 | 1 | 있음 | App.css, src/TodoList.tsx |
| 44 | 1593 | 1 | - | src/TodoList.tsx |
| 45 | 780 | 1 | 있음 | src/TodoList.tsx |
| 46 | 454 | 2 | - | - |
| 47 | 180 | 2 | - | - |
| 48 | 957 | 1 | - | App.css, index.css, src/App.css |
| 49 | 1430 | 1 | 있음 | App.css, src/TodoList.tsx |
| 50 | 1456 | 1 | 있음 | src/TodoList.tsx |
| 51 | 1389 | 1 | 있음 | src/TodoList.tsx |
| 52 | 375 | 3 | - | - |
| 53 | 659 | 2 | 있음 | TodoItem.tsx, TodoList.tsx |
| 54 | 501 | 1 | - | App.css, App.tsx, TodoItem.tsx, TodoList.tsx, index.css, main.tsx |
| 55 | 644 | 1 | 있음 | App.css, TodoList.tsx, src/TodoList.tsx |
| 56 | 1501 | 1 | 있음 | src/TodoList.tsx |
| 57 | 1564 | 1 | 있음 | src/TodoList.tsx |
| 58 | 1102 | 1 | 있음 | src/TodoItem.tsx |
| 59 | 857 | 1 | 있음 | src/TodoItem.tsx |
| 60 | 404 | 2 | - | - |
| 61 | 659 | 1 | 있음 | TodoList.tsx, TodoModal.tsx |
| 62 | 1531 | 1 | 있음 | src/TodoIModal.tsx, src/TodoModal.tsx |
| 63 | 1171 | 1 | 있음 | src/TodoIModal.tsx, src/TodoModal.tsx |
| 64 | 1201 | 1 | 있음 | src/TodoIModal.tsx, src/TodoModal.tsx |
| 65 | 1127 | 1 | 있음 | src/TodoIItem.tsx |
| 66 | 1186 | 1 | 있음 | src/TodoIItem.tsx |
| 67 | 1121 | 1 | 있음 | src/TodoIItem.tsx |
| 68 | 1309 | 1 | 있음 | App.css, src/TodoIList.tsx |
| 69 | 1794 | 1 | 있음 | src/TodoIList.tsx |
| 70 | 1927 | 1 | 있음 | src/TodoIList.tsx |
| 71 | 38 | 2 | - | - |
