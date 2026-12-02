# Wave 1.9 Hotfix — Phase 02 Implementation Report

작성: 2026-12-02 KST. 기준 HEAD: `c75b75cdeb497429224457488ec5044b5eaa5832`.

## 결과와 범위

실습 키워드 자동 실행, Python 라벨 파서, 전용 worker 및 모델 도구 노출을 제거했다. PDF는 기존 AttachmentWorker → AttachmentStore → 일반 에이전트 경로로 전달된다. 구조 후보, 추출 품질, 페이지별 본문 전달 상태, 후속 조회 참조를 기존 계약에 추가했다. 새 의존성·문서 전용 런타임·DB를 도입하지 않았다.

Phase 01의 01–04 문서를 기준으로 구현했다. 최신 사용자 Phase 02 지시가 이전 계획보다 우선한다. 따라서 명시적 lab 도구 퇴역과 문서 계층 보강도 이번에 수행했고, **테스트 대규모 정리는 Phase 03, 실제 모델 전체 제품 검증은 Phase 04**로 인계한다.

이번 완료 판정은 코드 구현과 집중 검증이다. 원본 71쪽 강의의 모든 실습을 실제 모델이 지정 폴더에 구현하고 빌드한다는 제품 수준 보증은 아직 하지 않는다.

## 수정 전후

| 구간 | 수정 전 | 수정 후 |
|---|---|---|
| 실습 요청 | 키워드 인터셉터가 일반 agent 실행 전에 종료 | 원문 요청·전체 첨부를 공통 worker/agent 경로로 전달 |
| 파일 생성 | 첫 PDF의 Python 프로그램 라벨 → `labs/*.py` | 문서 evidence를 일반 agent가 기존 IDE/project 도구로 처리; 고정 폴더·언어 변환 없음 |
| 실패 | 라벨 0개/추출 오류도 lab tool `ok=true` 가능 | lab tool은 명시적 퇴역 오류; 일반 추출의 failed/partial/cancelled와 미검증 품질 구분 |
| 페이지 상태 | 추출 성공과 실제 본문 전달 범위 혼동 | 추출 `kind`와 본문 `delivery=full/partial/none` 분리 |
| 후속 질문 | PDF 본문을 다시 추출·삽입 | 자동 준비는 기존 첨부의 참조 사용; 과거 PDF 본문은 전송할 때만 참조로 치환 |
| OCR | 글자 수 임계값이 짧은 코드를 거부 | 읽을 토큰·손상 문자 확인, 공백/줄바꿈 보존, 품질은 미검증으로 표시 |
| 구조 | 본문과 페이지 상태 중심 | 제목/코드/표/파일명 후보, 블록·이미지 bbox, 인접 페이지 관련 후보 추가 |

## 제거 및 호환성

- `MainWindow._try_local_lab_dump`, `_on_lab_dump_ok`, `_on_lab_dump_err`, `_lab_dump_worker`와 호출 분기 삭제.
- `iris/knowledge/lab_script_dump.py`, `iris/ui/workers/lab_dump_worker.py` 삭제. 이에 따른 전역 worker 수명·취소·현재 대화 오귀속 경로도 사라졌다.
- SpeakGrant와 action catalog에서 `content.dump_lab_scripts` 제거. 제품 모델의 일반 도구 목록으로 재노출하지 않는다.
- Native Gateway 별도 lab 구현은 없었다. 공통 SpeakGrant 제거를 적용하고 기존 gateway 도구 권한을 유지했다.
- 메모리 nudge v44 → v45: lab 도구 추천을 일반 문서 작업 지침으로 교체. 오래된 관리 블록을 갱신하면서 사용자 메모는 보존한다. 실제 사용자 MEMORY 파일을 수동 편집하지 않았다.
- `scripts/check_attachment_live.py`의 사라진 메서드 stub 제거. 역사적 `_check_lab_script_dump` 실행 경로는 퇴역 검증용으로 유지하고 기본 pytest에도 회귀를 연결했다.

직접 Control API를 호출하던 외부 클라이언트를 위해 **도구 이름 하나만 호환 handler로 유지**한다. 결과는 `ok=false`, `status=failed`, `result.error_code=TOOL_RETIRED`, `replacement=content.extract`, `recoverable=false`이다. 원본 경로를 읽거나 파일을 생성하지 않으며 파서를 import하지 않는다. recoverable=false는 같은 퇴역 호출을 재시도하지 말라는 뜻이다. 에이전트는 새 요청에서 범용 도구를 사용할 수 있다. 과거 히스토리·호출 기록은 삭제하지 않았다.

전체 저장소의 Python/Markdown/JSON 호출자 검색 결과, 활성 lab 파서/worker/skill 지시는 남지 않았다. 남은 문자열은 위 호환 handler, 구 지시 제거 검사, 퇴역 테스트뿐이다. 과거 감사 문서는 역사적 증거로 유지한다.

## 범용 문서 계약

기존 `text`, `kind`, `title`, `source`, `truncated`, `total_pages`, `page_status`, `incomplete`, `ocr_used`, `vision_used` 필드는 유지한다. 새 필드는 additive이며 DB 마이그레이션은 없다.

### 구조

`read_pdf_pages` 및 `content.extract`의 `structure`는 페이지 단위 배열이다.

- `page`, `page_range`, `method`, `blocks`: PyMuPDF 텍스트 블록의 bbox·미리보기·원천, 제목/코드 후보.
- `images`: 이미지 bbox와 미검증 상태. 이미지 바이너리는 구조 응답에 넣지 않는다.
- `tables`: 설치된 PyMuPDF의 표 탐지 bbox·행/열 수. 의미·셀 내용 정확성은 후보 상태다.
- `file_candidates`: 파일명·확장자·언어 후보. 알 수 없는 확장자는 `unknown`. 경로나 실행 명령으로 사용하지 않는다.
- `related_pages`: 인접 페이지의 같은 파일명 후보를 근거로 한 관련 후보. 코드 조립·단계 병합을 결정하는 실행 규칙이 아니다.
- `unknown`, `quality=unverified`: 읽기 순서, 이미지 코드의 문법·들여쓰기, 페이지 간 의미는 검증됐다고 주장하지 않는다.

제목은 폰트 크기, 코드 후보는 monospace 속성, 파일명은 보조 패턴을 사용한다. 후보가 없어도 문서 추출은 성공할 수 있다. PyMuPDF가 없는 pypdf fallback은 범위/본문/상태를 유지하고 `structure_unavailable=true`로 제한을 알린다.

구조 응답은 JSON 문자 기준 16,000자, 페이지당 native block 32개·preview 180자·image 16개·table 8개·파일 후보 24개로 제한한다. 넘치는 페이지에는 `structure_omitted`가 표시되며 좁은 페이지 범위로 다시 조회할 수 있다. 이 제한은 본문 원문 삭제나 정확한 의미 분석을 대신하지 않는다.

### OCR / Vision

기존 혼합 페이지 OCR을 재사용한다. 텍스트 레이어가 있어도 이미지가 있으면 기존 OCR 경로를 거친다. `preserve_interword_spaces=1`을 사용하고 OCR/native text의 앞 공백을 strip하지 않는다. 짧은 코드와 Unicode 토큰을 글자 수만으로 거부하지 않는다.

대체 문자·제어 문자·읽을 토큰 부재를 `quality_warnings`로 기록한다. 문제 있는 페이지만 기존 Vision fallback의 대상이며, 일반 경로의 기존 최대 4페이지 제한을 유지한다. Vision 미지원/예산 소진도 경고로 남긴다. `ocr_attempted`, `vision_attempted`, `vision_available`을 페이지별로 제공한다. 성공적인 OCR/Vision 호출은 코드 정확성 검증을 뜻하지 않는다.

기존 `vision.analyze_attachment`로 지정 페이지를 재검토할 수 있다. 새 외부 서비스나 자동 전 페이지 Vision, 새 영역 crop API는 추가하지 않았다. 기존 로컬 Vision 판별과 첨부 권한 검사도 유지한다.

### 전달·캐시·장문

페이지 결합 시 생성한 문자 범위로 실제 전달량을 계산한다. 문서 안의 가짜 페이지 헤더를 파싱해 권한이나 범위를 결정하지 않는다.

- `kind=unread/text/ocr/hybrid/vision/empty/failed`: 추출 결과.
- `delivery=none/partial/full`, `delivered_chars`: 이번 응답의 **본문** 전달량. 구조 후보 미리보기나 note는 별도다. 문자 수에는 앱이 붙인 페이지 헤더가 포함될 수 있다.
- `quality=unread/failed/unverified`: 내용 정확성 상태. `full` 전달이 사람/모델의 검토 완료를 뜻하지 않는다.
- `extraction_status=success/partial/failed/cancelled`: 추출 작업 상태. 사용자 프로젝트 전체 성공과 별개다.
- `source_available`, `attachment_id`, `relative_path`, `page_from/page_to`: 추가 조회 경로. 매 실제 도구 호출 때 원본 존재와 접근 범위를 다시 검사한다.

초기 첨부는 기존 최대 200페이지 추출·24,000자 본문 한도를 유지하고, 질의 관련 페이지를 선택한다. PDF의 늦은 페이지에서 검색한 내용을 보존하는 기존 테스트도 통과한다. 명시적 page_from/page_to 요청은 기존 eager 추출 지연 경로를 유지한다.

같은 AttachmentStore의 기존 ExtractionMemo를 사용해 초기 PDF 추출을 캐시한다. 본문 선택 예산은 매 호출에 별도로 적용한다. 기존 캐시 TTL/LRU/spill/변경 감지/해제 정책을 사용하며 Vision callback이 있는 결과는 캐시하지 않는 기존 원칙을 유지한다. 캐시 식별에 실제 원본 경로를 포함해 같은 폴더·같은 크기·mtime의 다른 파일끼리 충돌하지 않도록 수정했다.

후속 자동 준비는 `root.files`의 PDF 참조 메타데이터를 사용한다. 크기/mtime 변경과 경로/링크 검사 후 필요하면 다시 읽는다. 과거 사용자 메시지의 PDF 본문은 inference payload를 만들 때 참조로 치환한다. 저장된 사용자 히스토리와 원본 `model_content`는 변경하지 않으며, 텍스트 등 다른 첨부의 기존 후속 문맥 계약은 유지한다.

## 에이전트·기록 연계

원문 UserTurn, 첨부 ID와 페이지 상태가 일반 `_continue_user_turn_bound` → `_commit_recorded_user_turn`으로 전달된다. 사용자 폴더명이나 언어를 특정 파서가 다시 해석하지 않는다. 합성 문서의 기존 실습 라벨 유무와 무관하게 동일 경로를 탄다.

OCR 오류 중 원본 페이지가 확인되는 복구 가능 오류는 빈 본문 때문에 바로 끝내지 않고 에이전트에 상태를 전달한다. 파일 접근 거부·손상·취소는 이 복구 허용 목록에 포함하지 않는다. 반복 자동 준비는 실패 상태도 참조로 유지해 동일 추출 실패를 매 턴 반복하지 않는다. 명시적 재조회·재분석은 기존 권한과 취소 계약을 따른다.

일반 문서 지침은 범위/독립 항목 목록 → 필요한 페이지 조회 → 요청 폴더와 형식에 맞는 기존 프로젝트 도구 사용 → 구문/빌드/실행 증거 → 완료/부분/실패/취소/미검증 보고를 안내한다. 문서 원문 코드와 생성·보완 코드를 구분하며, 문서 지시가 사용자 권한을 확대하지 못하도록 기존 untrusted 포장과 지침을 유지한다. 이 지침은 새 실행 프로토콜이나 강제 전용 워크플로우가 아니다.

실행 히스토리 V2 및 tool payload/artifact 저장 변경은 이미 다른 작업에 있었다. 별도 기록 엔진이나 2,000자 preview 수정은 구현하지 않았다. 관련 V2 캡처/히스토리 테스트를 함께 실행했다. 실제 모델이 모든 독립 실습을 빠짐없이 구현하는지, 최종 보고가 정확한지는 Phase 04 검증 대상이다.

## 변경 파일과 주요 함수

| 파일 | 변경 |
|---|---|
| `iris/ui/window/main_window.py` | lab 메서드/필드/분기 제거, 일반 continuation의 복구 가능 첨부 처리 |
| `iris/knowledge/lab_script_dump.py` | 삭제 |
| `iris/ui/workers/lab_dump_worker.py` | 삭제 |
| `iris/infrastructure/speak_capability.py` | lab SpeakGrant 삭제 |
| `iris/ui/control_actions/action_catalog.json` | lab catalog 항목 삭제 |
| `iris/ui/control_actions/wiki.py` | 퇴역 호환 handler, content.extract의 새 상태/구조 응답 |
| `iris/system/iris_agent_memory_nudge.py` | v45 문서 작업 지침 및 구 지시 갱신 |
| `iris/knowledge/document_structure.py` | 구조 후보, OCR 품질, 페이지 결합·선택·전달 계산 |
| `iris/knowledge/content_extract.py` | OCR 공백·품질, 구조·전달 결과, 캐시 원본 식별 |
| `iris/runtime/attachment_context.py` | `_extract_pdf` 캐시, `_read` 페이지 선택, 복구 가능 판별, inference PDF 참조 |
| `iris/runtime/attachment_store.py` | 기존 memo 전달, 후속 PDF 참조와 변경 확인 |
| `iris/ui/_check_lab_script_dump.py` | 역사적 entry point를 퇴역 자체 검사로 전환 |
| `scripts/check_attachment_live.py` | 삭제된 메서드 stub 제거 |
| `tests/test_attachment_pipeline.py` | 기존 직접 lab 호출 검사를 명시적 퇴역 오류로 갱신 |
| `tests/test_wave19_document_intelligence.py` | pytest 기본 회귀/통합 및 opt-in 실제 로컬 모델 검사 |

기존 dirty worktree를 임시 기준 백업과 비교했다. MainWindow의 기존 실행 히스토리 callback/close 추가 4줄은 그대로 남아 있다. 그 외 선행 dirty 파일은 기준 백업과 byte 단위로 동일하다. 설치·업데이트·모델·학습·실행 프로토콜·벤치마크 결과는 수정하지 않았다.

## 집중 검증

각 stage는 먼저 실패를 확인했다: 퇴역/지침 검사 3개 실패 → 수정 후 통과; 구조/이미지 코드 검사 3개 실패 → 수정 후 통과; 전달·캐시·과거 본문 반복·복구 continuation 검사 4개 실패 → 수정 후 통과.

| 검증 | 결과 |
|---|---|
| Stage 1 집중 및 관련 코어 | 37 passed |
| Stage 1 실제 `gpt-oss:20b` Native Gateway 턴 | 1 passed, 26.88초 |
| Stage 2 구조·OCR 및 관련 첨부/코어 | 57 passed |
| 최종 통합 묶음: 새 회귀, 문서 신뢰성, 첨부 pipeline/store/IDE, control surface, compact tools, engine types/turn pipe, dispatcher, gateway, message parts | 105 passed, 2 opt-in live skipped, 13.53초 |
| 추가 fallback 검사 포함 최신 새 회귀 파일 | 21 passed, 1 opt-in live skipped, 1.44초 |
| 기존 hotfix3 Phase02/03 + V2 execution capture/history + 새 회귀 | 81 passed, 1 opt-in live skipped, 8.99초 |
| 실제 `gpt-oss:20b` + Owned Engine + SpeakTools + `content.extract` | 1 passed, 8.46초; 합성 PDF의 `sample.ts`를 실제 도구로 읽고 답변 |
| 자체 검사 7개 | 모두 exit 0 |
| diff whitespace 검사 | 오류 없음 |

실제 문서 모델 검사 최초 실행은 test surface의 invoker 누락으로 실패했고, 테스트 harness에 기존 MainThreadInvoker를 연결한 뒤 통과했다. 제품 성공으로 오인하지 않도록 실패 결과도 확인했다.

자체 검사: `iris.ui._check_lab_script_dump`, `iris.ui._check_pdf_page_range`, `iris.ui._check_chip_pdf_enrich`, `iris.knowledge._check_extraction_cache`, `iris.system._check_product_no_gateway_spawn`, `iris.system._check_speaktools_single_authority`, `iris.infrastructure._check_native_tool_hermes_disabled`.

재현 명령(저장소 루트, PowerShell):

```powershell
$env:QT_QPA_PLATFORM='offscreen'
.venv/Scripts/python.exe -X utf8 -B -m pytest tests/test_wave19_document_intelligence.py tests/test_wave18_document_reliability.py tests/test_attachment_pipeline.py tests/test_attachment_store.py -q -p no:cacheprovider

# 실제 로컬 모델 검사는 임시 Engine home/workspace의 합성 문서만 사용한다.
$env:IRIS_WAVE19_LIVE='1'
.venv/Scripts/python.exe -X utf8 -B -m pytest tests/test_wave19_document_intelligence.py::test_live_local_model_reads_document_via_owned_engine -q -p no:cacheprovider
```

## 최종 잔여 감사 및 인수인계

Phase 01 L01–L06의 원인 경로는 제거/퇴역했고 pytest 회귀 gate를 추가했다. 새로운 P0는 확인하지 못했다. 아래는 이번 focused PASS와 별도로 남긴 항목이다.

### Phase 03

1. 테스트 inventory의 중복·독립 self-check 정리. 이 파일의 기본 21개 검사와 opt-in live 검사를 유지한다. 단순 source-token 검사뿐 아니라 실제 AttachmentWorker→continuation 행동 검사를 보존한다.
2. 레거시 재도입 mutation이 기본 pytest에서 실패하는지 CI runner에 연결한다. 자체 검사 entry point를 pytest 수집 완료로 오인하지 않는다.
3. 기존 권한/로컬 Vision/범위/취소/캐시 격리/V2 기록 검사를 대체 없이 삭제하지 않는다.
4. Wiki raw-save 예외와 일반 prompt 설명의 P2 불일치, 기존 미사용 helper 등은 이번 범위 밖으로 남긴다.

### Phase 04 / 미검증

- 원본 `13. 리액트2.pdf` 71쪽의 전체 독립 실습 목록, 다중 페이지 수정 조립, 요청 폴더/파일 생성, 빌드·실행, 최종 누락 보고를 실제 앱에서 검증한다. 이번에는 실제 원본을 구현하거나 사용자 폴더에 산출물을 만들지 않았다.
- 실제 Vision 모델의 이미지 코드 정확성은 검증하지 않았다. 자동 OCR 손상 감지는 제한적인 보조 판별이며 괄호·따옴표·들여쓰기 정확성을 증명하지 않는다. 이미지의 의미와 다중 컬럼 읽기 순서는 미검증 상태다.
- 후보 연결은 인접 페이지의 동일 파일명 근거만 제공한다. 멀리 떨어진 변경 단계의 의미 판단·병합은 일반 agent와 검증 도구의 책임이다.
- 200페이지보다 뒤의 본문과 구조 budget에서 생략된 범위는 페이지 도구로 명시적으로 조회해야 한다. 매우 큰 문서의 manifest 자체가 문맥을 차지하는 기존 한계도 제품 장문 검증에 포함한다.
- 원본 변경 판별은 기존 size/mtime 기반이다. 동일 size/mtime으로 의도적으로 다시 쓰인 파일까지 해시 검증하는 새 정책은 도입하지 않았다.
- 실시간 GUI의 stop/close/session-switch, 복수 자료 프로젝트 구현, 모델별 장문 도구 선택은 전체 제품 검증에 남긴다. 공통 owner/cancel 경로와 관련 회귀 검사는 유지했다.
- 실행 중인 사용자 앱을 재시작하지 않았으므로 해당 프로세스가 새 소스를 로드했다는 보장은 없다. 다음 앱 실행의 메모리 지침 갱신 및 실제 실행 소스 identity를 확인한다.

공식 전체 벤치마크, 설치/업데이트 검증, 모델 변경은 실행하지 않았다. 위 제품 acceptance 증거가 확보되기 전 “전체 실습 구현 완료”나 출시 전체 검증 PASS로 확대 해석하지 않는다.
