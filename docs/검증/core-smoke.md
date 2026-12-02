# 코어 회귀 검사

2026-12-02: 기존 PowerShell 진입점은 pytest 그룹을 실행한다. 모델 호출은 기본 그룹에 포함되지 않는다.

```powershell
python -m pip install -r requirements-dev.txt
powershell -ExecutionPolicy Bypass -File scripts/run_core_smoke.ps1
powershell -ExecutionPolicy Bypass -File scripts/run_core_smoke.ps1 -Group documents
powershell -ExecutionPolicy Bypass -File scripts/run_core_smoke.ps1 -Group impact
powershell -ExecutionPolicy Bypass -File scripts/run_core_smoke.ps1 -Group product
```

| 그룹 | 범위 | 환경 |
|---|---|---|
| fast (기본) | 레거시 퇴역·실제 dispatch·우회 변이·도구 권한·기본 engine 계약 | 설치된 Python/Qt; 모델 없음 |
| documents | PDF/OCR/범위/추출 실패/취소/캐시/첨부 격리 | 실제 OCR 검사는 Tesseract kor+eng 필요; 없으면 이유와 SKIP |
| impact | 공통 runtime/기록/V2 payload/권한/Wiki/Browser/Email/Calendar | scripted provider 검사는 Owned Core 필요; 실제 모델 없음 |
| product | Chat/IDE Qt 연결, 문서→도구→다중 파일→히스토리 | UI 경계 double 및 실제 Engine/파일/DB; 실제 Theia/model 이해 증명 아님 |
| live | 실제 local model gateway, 문서 조회, 문서 기반 파일 생성·Python 실행 | Phase 04 명시적 opt-in, 설치된 Owned Core와 gpt-oss:20b 필요 |
| legacy-host | 기존 startup/setup/control/IDE tile 진단 보존 | 사용자 실행 앱에 접근할 수 있으므로 별도 실행 |

```powershell
# Phase 04에서만: 실제 로컬 모델을 호출하며 임시 workspace에 파일을 생성한다.
powershell -ExecutionPolicy Bypass -File scripts/run_core_smoke.ps1 -Group live
# 기존 host 진단은 설치·실행 환경을 먼저 확인한다.
powershell -ExecutionPolicy Bypass -File scripts/run_core_smoke.ps1 -Group legacy-host
```

pytest.ini는 tests/를 수집하며 tests/conftest.py는 기존 Qt bootstrap과 명시적 파일 그룹만 관리한다. 그룹은 서로 겹치므로 실행 수를 단순 합산하지 않는다. 모든 pytest 파일의 수집은 `python -m pytest --collect-only -q`로 확인한다. 전체 `pytest` 실행은 필요성을 판단한 뒤 수행한다.

JUnit XML은 기본적으로 고유 TEMP 디렉터리에 기록한다. `-ResultDirectory <path>`로 위치를 지정할 수 있다. exit 0만 runner 성공이며, collection error/0 collected도 실패다. XML의 SKIP을 PASS로 계산하지 않는다. 모델 검사는 별도 opt-in 전에는 UNVERIFIED다.

기존 자체 검사 원본을 pytest wrapper가 호출한다. setup gateway 옛 이름은 호환 alias로 남고 legacy-host runner는 정본 engine setup 모듈을 사용한다. 실습 parser 검사 파일은 삭제됐으며 `tests/test_wave19_document_intelligence.py`와 `tests/test_document_contracts.py`의 퇴역·실제 dispatch·변이 검사가 대체한다.

CI 정의: `.github/workflows/regression.yml`. 원격 CI 실행 여부와 실제 환경별 SKIP은 로컬 결과와 별도로 기록한다. 이번 실행 결과와 남은 실패는 `docs/code-review/wave19-hotfix/08_TEST_EXECUTION_REPORT.md`를 본다.
