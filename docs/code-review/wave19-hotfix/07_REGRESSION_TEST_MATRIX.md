# Phase 03 Regression Test Matrix

2026-12-02 KST. PASS는 실행한 계약의 범위만 뜻한다. Mock/scripted provider 검사를 실제 모델 이해 능력이나 실제 Theia 동작의 증거로 사용하지 않는다. 최종 실행 수와 원문 로그는 [08](08_TEST_EXECUTION_REPORT.md)에 있다.

## 계층과 실행 그룹

기존 pytest, unittest, Qt bootstrap, 독립 self-check를 유지했다. 새 테스트 프레임워크는 없다. `fast/documents/impact/product/live`는 실행 선택용 marker이며 한 파일이 여러 계층을 포함할 수 있다. L1~L4는 아래 검증 목적의 대응표다. 기존 문서에서 로컬 모델을 L3라고 부르던 자체 검사는 이번 표에서 L4에 대응한다.

## A. 문서 처리와 Fixture

| 요구 | 계층 | 검사·기대값 | 상태 |
|---|---|---|---|
| 일반 텍스트 PDF | L1/L2 | `test_wave19_document_intelligence::test_structure_without_legacy_labels`, 원문 코드·공백·파일명 후보 | PASS |
| 이미지 전용 PDF | L2 | `test_wave18_document_reliability::test_scanned_pdf_real_ocr`, 실제 OCR marker | PASS |
| 텍스트+이미지 | L2 | 같은 파일 `test_mixed_text_and_raster_pdf_reads_both`, 두 원천 marker 모두 포함 | PASS |
| 이미지 내부 코드 | L2 | `test_document_contracts::test_real_ocr_matches_synthetic_image_tokens[value...]`, `value=(42+1)` 토큰 비교; Phase02 짧은 코드·들여쓰기 보존 검사도 유지 | 영어 코드 PASS |
| 여러 페이지 코드 | L1/L2 | `test_multilanguage_multpage_code_matches_source`: 고정 Python/TSX/CSS 원문 각 줄, 순서, 관련 페이지·파일 후보 | PASS |
| 표 | L1/L2 | Phase02 `test_table_geometry_and_columns_are_candidates`: 2×2 표 geometry와 candidate | PASS |
| 다중 컬럼·일반 문서 | L1/L2 | `test_prose_two_columns_preserves_regions_without_claiming_order`: 두 컬럼 원문·bbox·읽기 순서 미검증 표시 | PASS, 의미적 읽기 순서는 UNVERIFIED |
| 한글/영어 혼합 | L2 | native CJK 문서 및 고정 이미지 `검증 CODE 7284` 원문 비교 | native PASS, 혼합 이미지 **FAIL: 4S CODE 7284** |
| 200쪽 이상 범위 조회 | L2 | 기존 201쪽 fixture 및 `_check_pdf_page_range`, 87쪽만 읽기·다른 페이지 unread | PASS |
| 일부 페이지 실패·복구 | L2 | `test_partial_page_failure_then_range_recovery`: 앞 4쪽 text, 5쪽 OCR 실패 → 해당 쪽 Vision double 재조회, 다른 쪽은 unread | PASS; 실제 Vision 정확성 아님 |
| 손상/암호화/빈 PDF | L2 | `test_attachment_pipeline::AttachmentTests`의 해당 사례, 서로 다른 error code | PASS |
| OCR 환경 없음 | L2 | 기존 missing engine/lang 계약 및 `test_repeat_ocr_failure_is_reference_not_automatic_retry` | PASS, 오류 주입 |
| Vision 없음 | L1/L2 | Phase02 `test_vision_repair_is_bounded_and_no_vision_stays_unverified`, available=false와 경고 | PASS |
| 처리 중 취소 | L2/L3 | `test_cancellation_during_ocr_keeps_unread_pages_and_does_not_fallback`, `test_worker_cancel_does_not_publish_prepared_result` | PASS |

Fixture는 모두 합성한다. `tests/document_fixtures.py`의 `PYTHON/TSX/CSS/FILES`가 PDF 생성 전 기대값이다. `프로그램 7-5`, 라벨 없는 `Card.tsx`, `style.css`, 여러 페이지의 순차 코드가 포함된다. 기존 이미지·201쪽·Office fixture도 재사용한다. 사용자 강의 PDF를 복사하거나 커밋하지 않는다. 혼합 OCR 기대값을 관측된 오답으로 바꾸지 않았다.

## B. 런타임·프로젝트·UI

| 요구 | 계층 | 검사 | 상태/범위 |
|---|---|---|---|
| 실제 PDF 요청 → 공통 worker → continuation | L3 | Phase02 실제 MainWindow method + AttachmentWorker 행동 검사 | PASS; 모델 선택 경계는 double |
| 실습 키워드가 있어도 자동 우회 없음 | L3 | 같은 행동 검사, 원래 UserTurn 객체·요청 폴더 보존 | PASS |
| 지정 폴더·다중 확장자·파일 생성 | L2/L3 | `test_document_product_flow`: Owned Engine + scripted HTTP provider → 실제 `content.extract` 2회 → `project.write_file` 3회 → `사용자 지정 폴더/main.py, Card.tsx, style.css` | PASS |
| 원문 및 생성 결과 비교 | L2/L3 | 위 파일 bytes/text와 사전 FILES 비교, Python AST 파싱·실제 subprocess 출력 `IRIS42` | PASS; TSX 전체 프로젝트 build는 L4 후속 |
| 편집기 열기 실패 | L3 | 같은 flow의 editor_opens=false: 실제 디스크 파일은 존재하나 tool ok=false, on_disk/content_match=true | PASS; 성공 위장 금지 |
| Chat·IDE 첨부 표시 | L3 | 기존 `test_ide_chat_attachments`, `test_workspace_chat`, `test_attachment_pipeline` Qt widget | PASS |
| 히스토리와 도구 결과 | L2/L3 | 새 flow의 원문 request/attachment ID + 실제 engine recorder의 call/result 수; 기존 V2 캡처·스토어·UI 검사 | PASS 범위는 08 참조 |
| 원문 재조회·부분 페이지 뒤 추가 조회 | L2 | 새 partial recovery 및 제품 flow의 1–2쪽 / 3–4쪽 조회 | PASS |

제품 flow의 **모델 응답과 IDE 브리지 경계는 double**이다. PDF 파서·AttachmentWorker·Owned Engine·SpeakTools·권한 확인·project action·파일 readback·DB·Python 실행은 실제 코드다. 승인 callback은 임시 fixture의 쓰기 단계에만 사용하고, 종료 후 별도 거절 검사로 기존 파일 보존을 확인한다. 실제 AI가 실습을 계획하거나 GUI 탭을 열었다는 증거는 아니다.

## C. 레거시 회귀

| 계약 | 검사 | 상태 |
|---|---|---|
| parser/worker/intercept 부재 | 기존 `test_lab_interceptor_and_parser_are_retired` 보조 정적 검사 | PASS |
| 다른 이름으로 우회 재도입도 실패 | `test_behavior_gate_rejects_reintroduced_early_exit`: 메모리에서 실제 MainWindow 함수에 조기 return 삽입 → 원래 행동 검사 `Called 0 times` 실패 확인 | PASS: mutant killed |
| 강제 lab 지시 없음·구 메모리 갱신 | 기존 nudge 내용/메모리 migration 검사 | PASS |
| 활성 모델 도구 등록 없음 | `test_retired_compatibility_never_executes_or_exposes_parser`: 실제 SpeakTools 호출 거절·schema 이름 부재 | PASS |
| 호환 API는 parser 실행/파일 쓰기 없음 | 같은 검사에서 유효한 legacy-label PDF 전달 전후 전체 임시 파일 bytes 비교 및 TOOL_RETIRED | PASS |
| 중복 도구 이름/실행 | schema unique, 기존 EngineToolsCatalogTests, 기존 scripted provider duplicate recovery, 제품 flow call/result 수 | PASS 범위는 08 참조 |
| 과거 문서에 이름이 있어도 허용 | 검사는 제품 코드·관리 nudge·도구 표면·실행 결과를 대상으로 함. 감사 문서/역사 기록은 검색 금지 대상으로 사용하지 않음 | 유지 |

## D. 장문·컨텍스트·저장

| 계약 | 기존/새 검사 | 판정 방법 |
|---|---|---|
| 원문 반복 삽입 금지 | Phase02 `test_prior_pdf_body_becomes_retrievable_reference`, follow-up preview 검사 | wire에서는 참조, 저장 history에는 원문 |
| 추출과 전달 구분 | `test_delivery_distinguishes_extraction_from_payload`, partial recovery | kind=text라도 delivery=none 가능 |
| 캐시 hit/invalidations | `_check_extraction_cache`, same-size/mtime 서로 다른 파일 식별, 파일 변경 시 재조회 | 실제 추출 호출 수·원문 title/페이지 수 비교 |
| 오류 반복 제한 | 새 `test_repeat_ocr_failure_is_reference_not_automatic_retry` | OCR 1회, 다음 턴 참조·동일 error code |
| 예산·원문 참조 | 기존 hotfix3 context, context effective, execution_store_v2/history_v2 | 원문/참조 계약 재사용; 독립 저장소 테스트 중복 구현 안 함 |
| 실패·부분·취소·미검증 | 기존 Phase02, 새 cancelled/partial/editor failure 검사 | 오류 상태와 quality를 별도 비교 |

동시 작업으로 바뀐 컨텍스트 테스트의 최초 실패와 최신 소스 재검증을 08에 구분한다. 과거 실패 XML을 삭제하거나 새 PASS로 덮지 않는다.

## E/F. 영향 범위와 안전

`impact` 그룹은 기존 Browser registry/intent, Email paging, Wiki save/model 선택, Calendar 실제 action/storage, Chat projects, Native Gateway, engine approval, V2 history/privacy/store, scripted provider ACL/재시도 검사를 재사용한다. 실행/학습 프로토콜·설치·공식 benchmark는 변경하지 않는다.

| 안전 항목 | 보장 |
|---|---|
| 첨부 범위/세션·경로 탈출 | `test_attachment_store` traversal/absolute/ADS/링크·교체 검사; 기존 attachment pipeline ownership |
| prompt injection | 실제 PDF에 권한 변경 지시를 넣고 untrusted 포장 확인; 다른 세션의 모델 전달 confirm/session 필드로도 content.extract 거절 |
| 기존 파일 무단 덮어쓰기 | 제품 flow 완료 후 human-confirm 거절 + 원본 bytes 보존, 기존 engine approval self-approval 금지 |
| 외부 OCR/Vision | Phase02 실제 route에 외부 endpoint spec 주입 시 image_reader=None, 기존 local Vision gate 유지 |
| 민감정보 | 기존 execution_capture_v2/history_v2/privacy/store 결과 검사; 합성 secret만 사용 |
| 실패 성공 위장 | TOOL_RETIRED ok=false, partial OCR 상태, editor failure의 ok=false와 실제 disk 상태 동시 확인 |

심볼릭 링크를 만들 수 없는 호스트의 V2 검사 1건은 명시적 SKIP/BLOCKED 환경 사유로 기록한다. 성공으로 계산하지 않는다.

## Phase 04 준비

`-Group live --collect-only`에 대응하는 실제 pytest 수집 결과는 3건이다. 실행은 이번 Phase에서 하지 않았다.

1. 기존 Native Gateway 실제 로컬 모델 턴.
2. 기존 Owned Engine + content.extract의 실제 문서 조회.
3. 신규 `test_live_document_project_files_and_execution`: scripted provider를 실제 로컬 모델로 바꾸고 같은 합성 PDF/고정 파일 기대값/실제 Python 실행을 검사. IDE 브리지 자체는 여전히 double이므로 실제 Theia 수동 acceptance를 추가해야 한다.

원본 71쪽 자료의 모든 독립 항목·최종 프로젝트 build, 실제 Vision의 이미지 코드·한영 OCR 보완, 실제 stop/close/session switch, 복수 첨부, 실제 UI 및 모델별 문맥 한도는 별도 Phase04 acceptance다. 현재 남은 혼합 OCR FAIL을 해소하기 전 필수 문서 gate 전체 PASS로 선언하지 않는다.
