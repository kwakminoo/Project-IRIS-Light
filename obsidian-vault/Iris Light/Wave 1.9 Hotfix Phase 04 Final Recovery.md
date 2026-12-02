# Wave 1.9 Hotfix Phase 04 Final Recovery

2026-12-02. IDE 파일 쓰기/readback와 편집기 활성화 상태를 분리했고, 동일 내용 재쓰기를 막았다. 닫히는 Monaco editor의 커서 예외를 수정했으며 실제 소스 앱의 두 파일 생성·열기·수정 경로는 통과했다. 설치본 tsserver 누락은 확인했지만 과거 활성화 실패의 직접 원인인지는 미확정이다. 설치본은 바꾸지 않았다.

활성 Ollama 턴 전체를 보호하여 History embedding을 보류하고 종료 후 처리한다. 128K 제품 생성 상한은 16,384이며 진전 없는 length 복구는 1회로 제한한다. 실행 증거 없는 파일/검증 완료는 unverified, 파일 증거만 확인한 전체 구현은 partial로 남긴다. 문서 추출 범위와 실제 제공/누락 범위를 구분한다.

집중 검사와 최종 fast 79 PASS. 최종 fast에서 발견한 PDF 참조 캐시 회귀는 수정 후 재검증했다. 이는 실제 GPT-OSS 제품 통과를 뜻하지 않는다. 원본 React/CV PDF hash는 일치하지만 실제 두 제품 턴은 이번 단계 **NOT_RUN**이다. 모델 unloaded/Commit 약19.55GiB로 기존 cold-load24GiB 보호에 막혔다.

동일60문항/B·C120건을 새 최종 소스 run `wave19-hotfix04-final-essential-01`로 동결했다. 이전 run을 보존했으며 현재120 NOT_RUN, 점수null이다.

**PRODUCT_READY=false / BASELINE_READY=false / Wave2 통합=BLOCKED / GPU_VALIDATION_PENDING=true.** 독립 IRIS-Model 학습 가능 여부와 제품 통합 준비는 별개다. 새 낮은 점수는 측정하지 않았으며 이 gate로 독립 학습을 차단하지 않는다.

저장소 문서: `docs/code-review/wave19-hotfix/phase-04-final/final-recovery-report.md`, `focused-validation-results.md`, `product-acceptance.json`, `baseline-status.json`, `final-handoff.md`. 재개 전 자원/학습 검사와 기존 보호 launcher를 사용하고, 두 원본 최초 실행 및 시스템 결함일 때만 1회 재검증 제한을 지킨다.
