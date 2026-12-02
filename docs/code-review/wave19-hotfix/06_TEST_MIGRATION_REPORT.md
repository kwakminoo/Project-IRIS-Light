# Phase 03 Test Migration Report

2026-12-02 KST. 기준 HEAD `c75b75cdeb497429224457488ec5044b5eaa5832` 및 Phase02 이후 dirty worktree. 실제 실행 판정은 [08](08_TEST_EXECUTION_REPORT.md), 요구별 매핑은 [07](07_REGRESSION_TEST_MATRIX.md)에 기록한다.

**테스트 구조 개편과 검증을 수행했다. 필수 문서 검사에 한영 혼합 OCR 정확도 FAIL 1건이 남아 있으므로 Phase03 전체 PASS 및 Phase04 전체 acceptance 진입 조건 충족을 선언하지 않는다.** 실패 검사는 정상 documents 그룹에 남겼으며 skip/xfail 처리하지 않았다.

## 선행 감사와 전수 재분류

Phase01의 `03_TEST_INVENTORY.md`, `04_IMPLEMENTATION_PLAN.md`와 Phase02 `05_IMPLEMENTATION_REPORT.md`, 실제 변경 코드를 대조했다. 전수 정적 자산 목록은 [06_TEST_MIGRATION_INVENTORY.json](06_TEST_MIGRATION_INVENTORY.json)에 파일별 기존 분류·최종 처분·근거·주제·import·test/assert 수·기본 수집 여부를 기록했다. 모든 파일을 실행했다는 뜻은 아니다.

| 기준 | 시작 | 종료 snapshot |
|---|---:|---:|
| 명명된 테스트/검사/fixture 자산 | 505 | 510 |
| AST `test_*` 함수 정의 | 1,582 | 1,610 |
| pytest 실제 수집 case | 1,657 | 1,708 |
| 제품 모듈 내 self-check 후보 | 115 | 115 보존 |

Phase01 목록은 504개였고 Phase02 문서 검사 1개가 추가되어 이번 시작은 505개다. 이번 작업은 자산 5개를 신설하고 1개를 제거했다. 작업 중 **다른 작업자가 `tests/test_wave19_hotfix_phase02.py`를 추가**하여 종료 510개가 되었다. 그 파일의 사례 증가도 전체 수집 수에 포함된다. 총 증가를 이번 작업의 테스트 작성 성과로 계산하지 않는다. parametrization/상속 수집 때문에 함수 정의 수와 실제 case 수는 다르다.

최종 처분 기록 511행(삭제 1 포함): KEEP 500, REWRITE 3, MERGE 2, RETIRE 1, NEW 5. 실행기·CI·의존성 설정은 아래 별도 목록으로 다룬다.

Phase01 INVESTIGATE 44개는 현재 import/주제/실행 부작용과 관련 API 존재를 대조하여 보존으로 정리했다. 설치/복구·에뮬레이터·음성·외부 UI 통합·benchmark·기존 live 진단은 이번 문서 변경의 폐기 대상이 아니다. 일부는 현재 host/model 환경이 필요한 수동 진단이므로 default gate로 무작정 실행하지 않는다. 타 작업 V2 테스트는 변경하지 않고 impact/product 그룹에서 재사용했다. KEEP는 **삭제하지 않는 판정**이며 모든 구현/환경에서 PASS라는 판정이 아니다.

115개 embedded 후보는 독립 테스트로 자동 수집하지 않는다. `__main__`에서 실제 프로그램이나 설치·서비스를 실행하는 코드도 포함되므로 해당 제품 코드를 이동/삭제하지 않았다. 외부 통합 소스와 공식 벤치마크/과거 결과도 보존했다.

## 삭제·수정·통합과 대체 보장

| 기존 자산 | 처분 | 근거 및 대체 |
|---|---|---|
| `iris/ui/_check_lab_script_dump.py` | RETIRE, 파일 1개 삭제 | Phase02에서 parser 테스트가 이미 퇴역했고 현재는 중복 source 부재 assert만 남음. 기본 pytest의 `test_lab_interceptor_and_parser_are_retired`, 실제 AttachmentWorker dispatch, 새 조기 return 변이 및 무쓰기 호환 검사로 대체. 유효한 독립 보장을 삭제하지 않음 |
| `iris/system/_check_gateway_legacy_isolated.py` | MERGE | 모듈 import/`__file__` 존재만 확인하던 중복 부분에서 정본 `_check_product_no_gateway_spawn.main()`을 실제 실행. default-no-gateway, sidecar-only, retired env script, owned cleanup negative는 유지 |
| `iris/system/_check_gateway_setup_step.py` | MERGE, alias 파일 보존 | 이미 정본 engine setup에 위임. legacy-host runner를 정본 이름으로 변경하고 외부 호출 호환 alias는 그대로 둠 |
| `iris/system/_check_speaktools_single_authority.py` | REWRITE | 결론에 쓰이지 않는 vendor 전체 문자열 scan 제거, 실제 stamp/source guard는 보존. callable main 추가. 원래 registry dispatch/alias/self-approval 차단 행동은 강한 native-disabled 정본 검사를 함께 수집하여 보장 |
| `iris/ui/_check_calendar.py` | REWRITE | 구 CALENDAR_OP 파싱은 별도 compatibility 함수로 유지. 현재 storage/timezone 검사에 실제 calendar.add_event/list_events 및 입력 실패를 추가 |
| `tests/conftest.py` | REWRITE | Qt bootstrap 보존, 명시적 실행 그룹과 실제 모델 3개만 live로 분리. 이름에 live가 있다는 이유로 GUI/registry 검사를 모델 검사로 분류하지 않음 |

삭제 때문에 실패하던 테스트를 숨기거나 보안 assertion을 낮추지 않았다. 기존 역사 문서의 삭제된 check 명령은 과거 증거로 보존하고, 최신 실행 안내에서 대체 경로를 명시했다.

## 신규 자산 5개

- `tests/document_fixtures.py`: 생성 전 고정된 Python/TSX/CSS 기대 원문, 과거 라벨·무라벨·다중 페이지 합성 PDF.
- `tests/test_document_contracts.py`: 다국어/native 코드 원문, 이미지 OCR 실제 토큰, 다중 컬럼, 부분 실패·복구·취소, 반복 오류, untrusted 자료 권한, 우회 변이, 퇴역 compatibility 무실행.
- `tests/test_document_product_flow.py`: 실제 Owned Engine/도구/파일/DB와 scripted provider·IDE 경계 double. 요청 폴더·3개 파일 readback·Python 구문 및 실제 출력, editor 실패·승인 거절. 동일 fixture의 실제 모델 opt-in 준비 포함.
- `tests/test_core_self_checks.py`: 안전한 기존 자체 검사의 정본 assert를 pytest에서 발견·실행. 별도 복사 구현 없음.
- `tests/test_test_architecture.py`: 기본 runner와 실제 `--collect-only -m fast` 결과에서 lab/dispatch gate 포함 및 모델 호출 분리 확인.

기존 Phase02 테스트와 이미지/201쪽/Office fixture, V2 history/result 저장 검사는 재사용한다. 모델이 자료를 이해한다는 주장에 mock 성공을 사용하지 않는다.

## 실행기·CI·의존성

기존 `scripts/run_core_smoke.ps1`은 기본 `fast`로 pytest를 호출한다. `documents`, `impact`, `product`, `live` 그룹과 기존 host 진단용 `legacy-host`를 제공한다. pytest exit code를 그대로 전달하며 0 collected/collection error를 성공 처리하지 않는다. 표준 JUnit XML에 실행 case와 SKIP/FAIL을 기록한다.

새 `pytest.ini`는 `tests/` 수집 경계와 marker 설명을 정의한다. 외부 integration 실행 스크립트와 vendor를 pytest가 우연히 실행하지 않게 하되, 해당 자산은 inventory와 명시적 실행 경로로 보존한다. 기본 전체 pytest 수집은 정상 완료했고 공식 모델 benchmark는 실행하지 않았다.

`requirements-dev.txt`는 기존 requirements와 pytest 9 계열만 선언한다. 새 제품 의존성/테스트 프레임워크를 추가하거나 로컬 환경에 패키지를 설치하지 않았다.

저장소에는 기존 tracked CI workflow가 없었다. `.github/workflows/regression.yml`에 Windows/Python 3.13 fast gate와 JUnit 업로드를 추가했다. **원격 CI 실행은 UNVERIFIED**이며 push/배포하지 않았다. OCR/Owned Core 등 외부 실행 전제는 그룹별로 구분했다.

최신 사용 안내는 `docs/검증/core-smoke.md`로 갱신했다. old setup/GUI smoke를 지운 것이 아니라 별도 host 그룹으로 보존했다. 기본 회귀 검사가 과거 live 진단의 환경 우연성에 의존하지 않게 했다.

## 검증 과정 및 남은 범위

1. 기본 runner·group 연결 검사를 먼저 추가하여 2 FAIL을 확인한 뒤 실행기를 수정했다. 이후 기본 그룹 PASS.
2. 실제 MainWindow 함수에 이름 없는 조기 return을 주입했을 때 기존 dispatch assertion이 실패함을 확인했다. 제품 소스 파일을 디스크에서 변조하지 않았다.
3. 신규 제품 flow의 IDE double에 빠진 host callback을 보완했다. 디스크 파일은 생성됐지만 editor open이 실패한 경우 file-write 이벤트는 발생하고 tool ok=false인 것이 실제 계약임을 검증했다. 실제 실패를 Mock 성공으로 바꾸지 않았다.
4. 새 한영 혼합 OCR 원문 비교는 실제 오인식을 발견했다. 글자가 있다는 이유로 성공 판정을 바꾸지 않았다. 해상도/언어/PSM 진단에서도 오인식이 남아 있으며 제품 OCR 로직·설치 언어팩을 임의 변경하지 않았다.
5. 영향 검사의 최초 context 실패는 실행 중 다른 작업자가 파일을 변경한 시점과 겹쳤다. 해당 코드는 수정하지 않고 최신 소스로 focused 및 impact 전체를 재검증했다. 최초 FAIL XML과 최종 PASS XML을 모두 보존했다.

다른 작업자의 runtime/context/artifact 구현, 설치·업데이트·학습·실행 프로토콜, 모델 및 공식 결과를 수정하지 않았다. Phase03 변경은 테스트·fixture·runner·CI·검증 문서다. Phase04의 실제 모델 전체 제품 검증은 실행하지 않았다.

Phase04 인수인계: 혼합 OCR FAIL 원인을 먼저 해결하거나 실제 로컬 Vision 복구까지 정확성 증거를 확보해야 한다. 기존 오답을 기대값으로 바꾸거나 해당 검사를 제외해서는 안 된다. 이후 live 3개 및 원본 전체 구현·실제 IDE·빌드/취소/세션 전환 acceptance를 수행한다.
