# Wave 1.9 Hotfix Phase 03 Essential Baseline

2026-12-02 KST. 판정 **GPU_VALIDATION_PENDING**. 선행 검증을 감사하고 평가 harness를 최소 보완했다. 공식60문항 × B/C=120건과 학습 전후 평가 계약을 고정했으나 Windows Commit reserve 부족으로 공식 평가를 시작하지 않았다. NOT_RUN120, 모든 공식 score=null이다.

현재 GPT-OSS20B 원본 MXFP4, 131072, 실제Q8 K/V, Flash Attention, Parallel1, 전용11437을 확인했다. 기존 Phase02 핵심 파일10개 hash가 동일하여 통과한 검증을 재사용했다. Track C Artifact 저장/조회 연결, SWE 공통 실제 수정·검증 계약, Tau2 실패 역할 및 고정 runner 계획을 보완했다.

실제 합성 native 작업은 로그1회 실행, 163974 bytes 완전 저장, metadata 조회에 성공했다. 모델의 지원되지 않는 preview 요청 등과 Commit8GiB 보호 중단으로 실제 파일 수정은 미완료였다. 이를 benchmark 점수나 완료 성공으로 계산하지 않는다. 새로운 공식 성능 개선이나 32K 대비 인과 효과는 아직 판단할 수 없다.

기존 결과 및 사용자 데이터는 보존했고 IRIS-Model을 수정하거나 학습/사용자 프로세스를 종료하지 않았다. 독립 모델 개발은 가능하나 학습 전 baseline은 미확정이다.

- 저장소 인계: `docs/code-review/wave19-hotfix/phase-03/final-handoff.md`
- 5종 필수 표: `benchmark-analysis.md`
- 고정 문항/코드/평가기/예산: `evaluation-manifest.json`, `selection.json`, `baseline-profile.json`
- 재개: `.venv\Scripts\python.exe -X utf8 docs/code-review/wave19-hotfix/phase-03/resume.py --execute`
- MK1 비교 계약: `pre-training-evaluation-contract.md`. Simulator/Judge는 Base로 유지하며 역할 분리 운영 검증은 후속이다.

[[Wave 1.9 Hotfix Phase 02 Context Engineering]] · [[프로젝트 개요]]
