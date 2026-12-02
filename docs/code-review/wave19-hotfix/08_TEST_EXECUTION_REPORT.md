# Phase 03 Test Execution Report

2026-12-02 KST. **최종 판정: FAIL — 필수 문서 정확도 검사 1건 미해결.** 테스트 개편·분류·실행기·변이 검증·L4 준비는 수행했지만 Phase03 전체 PASS 및 Phase04 전체 acceptance 진입 조건은 충족하지 못했다.

## 최종 실행 결과

| 실행 그룹 | PASS | FAIL | SKIP | 실제 소요 | 증거 |
|---|---:|---:|---:|---:|---|
| fast | 78 | 0 | 0 | 6.45초 | [fast.xml](phase03-results/final/fast.xml) |
| documents | 89 | 1 | 0 | 12.43초 | [documents.xml](phase03-results/final/documents.xml) |
| product | 32 | 0 | 0 | 32.93초 | [product.xml](phase03-results/final/product.xml) |
| impact | 203 | 0 | 1 | 206.21초 | [impact.xml](phase03-results/final/impact.xml) |
| 타 작업의 새 context/tool/artifact 검사 추가 확인 | 24 | 0 | 0 | 8.06초 | [impact-additions.xml](phase03-results/final/impact-additions.xml) |

그룹은 기존 검사를 공유한다. 중복 제거한 실제 case ID 기준 **345 PASS / 1 FAIL / 1 SKIP**, 총 347개다. 합계 계산과 실제 실행된 모든 case ID·상태·시간은 [execution-summary.json](phase03-results/execution-summary.json)에 있다. 단순 그룹 합계로 테스트 개수를 부풀리지 않았다.

전체 pytest **수집**은 시작 1,657 → 최종 1,708 case, collection error 0. 이는 전수 실행 결과가 아니다. [수집 전](phase03-results/collection-before.txt), [수집 후](phase03-results/collection-final.txt)를 보존한다. 선택 그룹 외 1,361개는 이번 최종 실행 집합에서 UNVERIFIED이며, 실패 회피를 위해 삭제한 것이 아니라 영향 범위를 기준으로 실행하지 않은 기존 자산이다.

실제 모델 `live` 3개는 `--collect-only`로 준비만 확인했으며 **UNVERIFIED / 미실행**이다. Phase04 opt-in 전에는 모델 호출이 발생하지 않는다. 원격 CI도 **UNVERIFIED / 미실행**이다.

## 미해결 FAIL: 한영 혼합 이미지 OCR

- Case: `tests/test_document_contracts.py::test_real_ocr_matches_synthetic_image_tokens[검증 CODE 7284-True-검증CODE7284]`.
- 고정 합성 원문: `검증 CODE 7284`. Windows Malgun 폰트로 이미지 생성 후 PDF에 삽입. 실제 Tesseract `kor+eng` 경로 사용.
- 기대: 공백 정규화 후 `검증CODE7284` 포함.
- 실제: `[쪽 1]\n4S CODE 7284`.
- 영어 이미지 코드 `value = (42 + 1)`의 토큰 비교와 native 한영/코드 비교는 통과했다. **텍스트 존재만으로 한영 이미지 정확성을 보증할 수 없다.**

해상도 130/180/200/260 DPI 및 kor/eng+kor/kor+eng, PSM 3/6/11을 진단했다. 해당 원문의 정확한 인식은 얻지 못했다. DPI 증가만으로 고쳐졌다고 보고하지 않는다. `kor` 단독은 `검 승 0206 7284`, 혼합 언어 경로는 `4S` 또는 `AS`로 오인식했다.

현재 제품은 OCR 품질을 `unverified`로 표시하지만, 이 경우 잘못 읽힌 결과도 일반 토큰으로 보이기 때문에 Phase02의 replacement/control-character 휴리스틱만으로 자동 Vision 재검토 대상으로 감지되지 않는다. **이는 확인된 OCR 정확도 한계이며 새로운 합성 입력으로 드러난 문제다.** 모든 문서가 실패한다는 뜻도, 정확도 검사 PASS라는 뜻도 아니다.

기대값을 오답에 맞춰 수정하거나, 이 case를 skip/xfail로 돌리거나, 실행 그룹에서 제외하지 않았다. 특정 단어 치환·강의 파서·무조건 외부 Vision 전송 같은 우회도 도입하지 않았다. 테스트 원문·설치 언어팩·제품 OCR 구현은 그대로 두었다.

후속 조치: 범용 OCR confidence/복수 읽기 불일치 또는 기존 로컬 Vision을 이용한 제한된 재검토 전략을 먼저 검증해야 한다. 실제 로컬 Vision이 이 원문을 복구하는지는 이번에 호출하지 않았으므로 UNVERIFIED다. 새 외부 OCR/Vision 서비스나 설치 변경으로 무단 해결하지 않는다.

## SKIP / BLOCKED 환경 사유

`tests/test_execution_management_v2.py:118`의 심볼릭 링크 검사는 `host does not permit symlinks` 사유로 SKIP 1건이다. 해당 환경 조건은 BLOCKED이며 PASS로 계산하지 않는다. 보안 assertion을 삭제하지 않았다. 같은 그룹의 다른 경로·첨부·권한·승인·privacy 검사는 정상 실행했다.

이 호스트에는 OCR 및 kor/eng 언어팩이 있어 문서 정확도 검사를 실제 실행했다. 다른 환경에서 없으면 새 OCR 검사는 `BLOCKED: local OCR unavailable` 또는 언어팩 부족 사유를 가진 SKIP으로 표시한다. CI green을 OCR 정확도 검증 완료로 해석하면 안 된다.

Calendar의 `datetime.utcnow()` deprecation warning은 기존 제품 코드에서 나왔다. 오류를 무시하는 필터를 추가하지 않았으며 이번 테스트 개편에서 관련 없는 제품 API를 바꾸지 않았다.

## RED → 수정/재확인 기록

| 관찰 | 조치 | 판정 |
|---|---|---|
| 기본 runner/group 검사 2개 FAIL | pytest fast 진입점·수집 그룹 추가 | PASS |
| 실제 dispatch 함수에 다른 이름의 조기 return 삽입 | 원래 행동 검사의 `Called 0 times` 실패를 metatest로 확인 | PASS, mutant killed |
| 제품 테스트 IDE double에 workspace wait/file-write callback 누락 | 실제 host 계약에 맞게 double 보완, 실제 파일/도구 실패 assertion 유지 | PASS |
| 파일 생성 후 editor open 실패 | `ok=false`와 `on_disk/content_match=true`, write 이벤트 발생을 함께 확인 | PASS; 부분 결과를 성공으로 덮지 않음 |
| 최초 impact의 context cleanup 검사 FAIL | 타 작업자가 실행 도중 context/test를 수정한 사실 확인. 덮어쓰지 않고 최신 focused 검사 및 전체 impact 재실행 | 최신 PASS |
| 새 한영 OCR 정확도 FAIL | 동일 고정 원문으로 재현·DPI/언어/PSM 진단; 기대값·실행 유지 | **FAIL 미해결** |

최초 impact 결과는 202 PASS / 1 FAIL / 1 SKIP, 177.03초였다. [최초 XML](phase03-results/impact.xml)을 남겨 두고 최종 결과는 별도 `final/`에 기록했다. 실제 최초 오류는 예전 `omitted` 내용 expectation과 새 artifact 참조 구현이 달랐던 것이며, 파일 수정 시각 16:52–16:55 KST와 겹쳤다. 최신 테스트는 artifact_read/ID/원문 보존을 검증하며 통과했다. 이 작업에서 그 runtime/test 소스를 수정하지 않았다.

타 작업의 신규 `test_wave19_hotfix_phase02.py`는 tool discovery, 원문 artifact 범위 조회·검색·무결성·세션 위조 거절·재실행 방지·context 유지 검사다. 내용을 확인한 뒤 그대로 `impact`에 연결하고 별도 24 PASS를 기록했다. 동일 저장/참조 테스트를 다시 작성하지 않았다.

## 실행 범위와 출처

검사 환경은 저장소 `.venv/Scripts/python.exe`, Python 3.13, pytest 9, Qt offscreen이다. runner는 UTF-8, `-B`, `PYTHONDONTWRITEBYTECODE=1`, pytest cacheprovider 비활성화를 사용한다. 합성 파일·DB·Engine home은 테스트 임시 디렉터리에 생성한다.

L2/L3 제품 flow는 실제 AttachmentWorker → Owned Engine → SpeakTools → `content.extract` 2회 → `project.write_file` 3회 → 요청된 한글 폴더의 3개 파일 → readback/히스토리 → 실제 Python 실행을 검증한다. HTTP provider와 IDE bridge의 UI 경계는 scripted double이다. 실제 모델 추론·실제 Theia 탭 동작으로 표현하지 않는다.

사용자의 실행 중 앱을 종료·재시작하지 않았고 실제 강의 PDF를 사용하거나 복제하지 않았다. 공식 모델 benchmark, 설치/업데이트, 학습 및 IRIS 실행 프로토콜 변경은 수행하지 않았다. 전체 테스트 반복 실행도 하지 않았다. 전체 영향 그룹 재실행은 동시 runtime 변경으로 최초 실패가 발생했기 때문에 필요했다.

`execution-summary.json`에 검사 종료 시 주요 runtime/test SHA-256 snapshot을 남겼다. 동시 작업이 있었으므로 이 결과는 해당 worktree snapshot의 증거이며 이후 코드까지 자동 보증하지 않는다. Phase03의 제품 코드 수정은 없고, runtime/context/artifact/privacy의 동시 변경은 다른 작업자가 수행했다.

## 재현 명령

저장소 루트, PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_core_smoke.ps1 -Group fast -ResultDirectory .tmp/phase03-recheck
powershell -ExecutionPolicy Bypass -File scripts/run_core_smoke.ps1 -Group documents -ResultDirectory .tmp/phase03-recheck
powershell -ExecutionPolicy Bypass -File scripts/run_core_smoke.ps1 -Group product -ResultDirectory .tmp/phase03-recheck
powershell -ExecutionPolicy Bypass -File scripts/run_core_smoke.ps1 -Group impact -ResultDirectory .tmp/phase03-recheck

# 변이 검사는 디스크의 제품 코드를 수정하지 않는다.
.venv/Scripts/python.exe -X utf8 -B -m pytest tests/test_document_contracts.py::test_behavior_gate_rejects_reintroduced_early_exit -q

# 수집 확인이며 모델 실행 아님
.venv/Scripts/python.exe -X utf8 -B -m pytest -m live --collect-only -q

# Phase 04에서만 실제 로컬 모델·임시 파일 생성 실행
powershell -ExecutionPolicy Bypass -File scripts/run_core_smoke.ps1 -Group live -ResultDirectory .tmp/phase04-results
```

`documents`는 현재 동일 OCR 입력에서 exit 1이 예상된다. 실패를 건너뛰는 별도 green 명령을 제시하지 않는다. 일반 `pytest`로 실행해도 해당 case는 활성 상태다.

## Phase 04 인수인계 판정

- 테스트 발견/실행기/퇴역/변이/권한·기록/제품 연결 구조: 검증 완료 범위는 위 PASS 증거에 한정.
- 필수 문서 정확도: **FAIL 1**, 수정 및 재검증 필요.
- 링크 권한이 필요한 보안 case: **BLOCKED 환경 / SKIP 1**, 가능한 호스트에서 재실행.
- 실제 모델·실제 Vision·전체 원본 자료 구현·TSX 프로젝트 build·실제 UI lifecycle·원격 CI: **UNVERIFIED**.

따라서 전체 acceptance의 진입 조건은 미충족이다. 다음 단계의 첫 작업은 OCR 실패 복구와 미검증 환경 확인이며, 이 결과를 해결한 뒤 합성 live 3개와 원본 71쪽 전체 구현·독립 항목 누락·파일/빌드/실행·stop/close/session switch 검증으로 진행한다.
