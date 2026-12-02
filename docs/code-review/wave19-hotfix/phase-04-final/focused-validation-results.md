# Focused validation results

2026-12-02 KST. 중복 실행 수를 합산한 총 PASS 숫자는 사용하지 않는다. 개별 JUnit은 [validation-index.json](validation-index.json)에 있다.

| 범위 | 최종 증거 | 결과 |
|---|---|---|
| 파일 부분 성공·재쓰기 방지 | stage01-green.xml | 3 PASS / 1 deselected |
| generation/embedding 예약·해제와 기존 runtime/worker | stage02-green.xml | 25 PASS |
| 최종 runtime/host evidence/product CPU 경로 | final-runtime-focused.xml | 33 PASS / 2 live deselected |
| 문서 범위·page window·injection·Wiki 분기 | document-focused.xml | 12 PASS / 32 deselected |
| 새 13개 회귀 + 첨부 참조 캐시 회귀 | cache-focused-final.xml | 14 PASS |
| Worker 완료 상태 및 Sidecar 계약 | worker-status-final.xml | 38 PASS |
| 실제 MainWindow + 소스 IDE 대표 경로 | ide-app-results.json | 새 TSX 2개/연속 열기/1개 수정/readback PASS |
| 닫히는 Monaco editor 상태 | ide-state-red.log → ide-state-green.log | 재현 FAIL → PASS |
| TypeScript source build + Theia bundle | 기존 tsc 및 patch-theia-build.js 실제 실행 | exit 0; 생성 bundle hash는 ide-installation-evidence.json |
| 최종 기본 fast | fast/fast.xml, core-smoke.log | **79 PASS / 0 FAIL / 0 SKIP** |
| 원본 PDF SHA256 | product-acceptance.json | 두 원본 모두 일치 |
| GPT-OSS 실제 제품 두 시나리오 | product-acceptance.json | NOT_RUN / GPU_VALIDATION_PENDING |
| 고정 baseline | baseline-status.json | 120 NOT_RUN / score=null |

기존 Phase 03 345 PASS와 OCR/Wiki 집중 통과 기록을 재사용하며 전체 matrix를 반복하지 않았다. 이전 host symlink SKIP은 계속 SKIP이며 이 표의 fast 0 SKIP이 과거 skip 해소를 의미하지 않는다.

## 실패에서 수정까지

- stage01-red: 파일 생성 후 편집기 실패 응답의 부분 성공 상태 누락. readback 및 재쓰기 방지 수정 후 green.
- stage02-red: generation/embedding 보호 미구현. worker drain/cancel/failure 해제 검사로 검증.
- stage03-contract-red: 128K 예산·의도·문서 coverage·bounded recovery 계약 실패 후 구현. stage03-red.xml은 테스트 편집 중 collection 오류라 제품 실패로 계산하지 않는다.
- relevant-core-initial: 기존 예산 assertion이 8,192였던 계약 갱신 필요. relevant-core-final의 stale artifact UI catalog 실패는 worker-status-final의 동일 testcase PASS로 대체됐다. 최초 실패 기록은 그대로 보존했다.
- execution-red: IDE 명령 실행 요구에도 텍스트만으로 완료 가능. 성공한 종료 코드 요구 후 final-runtime-focused 통과.
- 최초 core smoke: 78 PASS/1 FAIL. 새 `document_coverage`가 PDF 참조 캐시에 들어가 `Attachment` 생성자 TypeError. 파생 필드를 참조 경계에서 제거하고 payload 생성 때 재계산한다. 기존 회귀에 coverage assertion을 추가했고 14 PASS 확인 후 fast 재실행 79 PASS. [최초 fast](fast-before-cache-fix.xml), [최초 로그](core-smoke-before-cache-fix.log)를 보존한다.

요청한 기본 fast는 제품 수정 완료 시 실행했다. 발견된 실제 회귀를 고쳤기 때문에 마지막에 한 번 더 실행했다. 마지막 fast 이후 제품 코드는 변경하지 않았다. 기존 datetime.utcnow 경고 2개만 있으며 별도 개선 범위로 남겼다.

## 재현

저장소 루트 PowerShell:

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest tests/test_wave19_final_recovery.py tests/test_wave19_document_intelligence.py::test_followup_preview_uses_reference_and_changed_file_is_reread -q
node integrations/iris-ide/scripts/test-editor-state.cjs
.venv/Scripts/python.exe -X utf8 docs/code-review/wave19-hotfix/phase-04-final/app_ide_probe.py
./scripts/run_core_smoke.ps1 -ResultDirectory .tmp/phase04-recheck
```

`app_ide_probe.py`는 모델 없는 실제 Qt/IDE 경로 검사이고 원본 PDF acceptance가 아니다. 기존 결과를 보존하려면 별도 증거 디렉터리로 복사해 실행해야 한다. 실제 LLM·학습·카메라·대규모 다운로드는 실행하지 않는다.
