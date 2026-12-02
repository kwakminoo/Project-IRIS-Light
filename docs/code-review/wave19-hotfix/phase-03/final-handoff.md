# Wave 1.9 Hotfix Phase 03 인수인계

2026-12-02 KST. **GPU_VALIDATION_PENDING**. 필수 코드 검토·평가기 보완·CPU 검증과 평가 계약 동결을 수행했다. 실제 GPU 합성 검증도 시도했으나 Commit 보호 기준에 걸려 종합 파일 수정 작업을 완료하지 못했다. 공식 기준 평가120건은 전부 NOT_RUN이며 학습 전 성능 확정이나 WAVE2_READY로 보고하지 않는다.

## 완료한 작업

- Phase01·02 최종 인계/진입 gate와 recovery05를 검토했다. Phase02 주요 구현·검증 파일10개 hash가 동일해 기존 통과 증거를 재사용했다.
- 현재 `/api/show`/`ps`/runner/daemon에서 원래 GPT-OSS20B MXFP4, 131072, 실제Q8 K/V, Flash Attention, Parallel1, 전용11437을 확인했다. 선택 프로필은 과거의 제한적 안정 구동값을 유지한다.
- Track C 평가에도 제품의 scoped Artifact 저장·조회 구현을 연결했다. SWE 양 트랙에는 실제 소스 수정·테스트·patch 확인을 요구하는 같은 최소 계약을 추가하고 stdout/stderr 원본을 보존했다. Tau2에는 오류 당시 역할 기록을 추가했다. 공식 reward/checker를 변경하지 않았다.
- 기존 runner에 고정 ID 계획/준비 전용 모드/벤치마크 순차 실행을 추가했다. 고유60문항, B/C120건, linked30/new30, 모델·코드·데이터·평가기·예산을 새 run으로 고정했다.
- 새 회귀+관련 benchmark26 passed, native 경계8 passed, 관련 Core/Artifact51 passed, 마지막 집중5 passed. 수치에 중복이 있으므로 합산하지 않는다. 공식 BFCL 합성 정답/오답과 복수 제출2개를 확인했다.
- 기존 보고서120개 및 원본200개 item의 hash가 이전 증거와 일치한다. 과거 C17개 유효성 보류를 유지하고 기존 사용자 변경/데이터를 보존했다.

## 실제 결과

합성 다단계 native 작업은 12개 실제 모델 응답, 원본 로그 실행1회, 163974 bytes 완전 저장 및 metadata 조회까지 수행했다. 모델의 잘못된 파일 경로/지원되지 않는 preview 요청 후 Commit8GiB 보호 기준으로 다음 호출을 차단했다. patch 없음, 실제 테스트 exit1, 전체54.40초. 이것은 정상 완료나 공식 score가 아니다. 상세는 [final-validation.md](final-validation.md), [failure-attribution.md](failure-attribution.md).

공식 평가 실행 전 Commit 여유는 약8.04GiB로 warm-start10GiB 기준에 못 미쳤다. Windows/WSL에서 QLoRA 학습은 발견되지 않았다. 다른 사용자 프로세스 종료·시스템 설정 변경·강제 모델 로딩 없이 보류했다.

18:34 KST 종료 확인에서도 Commit 여유 약8.86GiB로 재개 기준 미달이었다. 작업 중 HEAD 이동은 관측했지만 고정 코드 hash는 일치한다. 이번 작업이 별도 commit/push를 수행한 것은 아니다.

| 기준 평가 | 계획 B / C | 실제 시도 | 유효 채점 | NOT_RUN |
|---|---:|---:|---:|---:|
| IFEval | 10 / 10 | 0 | 0 | 20 |
| BFCL V4 | 30 / 30 | 0 | 0 | 60 |
| Tau2-Bench | 15 / 15 | 0 | 0 | 30 |
| SWE Verified | 5 / 5 | 0 | 0 | 10 |
| 합계 | 60 / 60 | 0 | 0 | 120 |

미실행·미채점 점수는 null이다. 32K 평가 대비 성능 향상, context 차단 감소, 실제 업무 성공률 개선을 주장할 근거는 아직 없다. 과거200건의 유효 채점125건(17개 caveat/진단 제외), 컨텍스트 차단36건 및 조건 차이는 [benchmark-analysis.md](benchmark-analysis.md)에 별도 기록했다. 이 문서에 요청된 환경/성능/과거비교/실패방향/Wave2 판정의 다섯 표가 있다.

## 완료 조건 감사

| 조건 | 판정 |
|---|---|
| Phase01·02 핵심 구현 증거 | 충족, 기존 종합 GPU 미완료 한계 유지 |
| 최대 context/KV 실제 적용 | 현재128K/Q8 관측 충족, 무제한 안정성 아님 |
| Core/Ollama context 동기화 | 충족 |
| 주요 도구/재조회 정상 동작 | 부분 충족; product 실제 search/read 재사용, 새 평가 metadata PASS, 종합 수정 미완료 |
| 공통 평가기/Provider 중대 결함 부재 | 집중 CPU/공식 합성 범위 충족, 새4종 live 평가는 미완료 |
| 4종 기준 결과 또는 명시적 미완료 근거 | 자원 gate/NOT_RUN 목록 확보; score 없음 |
| 모델/시스템 원인 구분 | 충족, 종합 실패 MIXED |
| MK1 고정 평가 계약 | 문서/manifest 저장. MK1 실물 role 분리 운영 검증은 후속 |
| 기존 결과/사용자 데이터 보존 | 기존 보고서120/원본200 hash 일치 |

## 남은 작업

1. 자원 회복 후 고정120건을 재개하고 공통 채점 집합/전체 coverage/비용을 별도 집계한다. 낮은 모델 점수를 이유로 재시도하거나 쉬운 문제로 교체하지 않는다.
2. 충분한 자원에서 새로운 증거 ID로 native archive→content retrieval→actual edit→test 종합 검증을 마친다. 이번 실패 기록은 보존한다.
3. MK1 실물 평가 시 Base Simulator/Judge를 유지하도록 역할 공급을 검증한다. 현재 Base alias를 세 역할에 통째로 교체해서 비교하지 않는다. 코드 변경이 필요하면 같은 새 코드의 Base 비교군을 다시 새 run으로 측정한다.
4. BFCL web/vector 미준비, seed 결정론, 다른 PC 재현, QAT 후 KV 비교는 명시적 후속 범위다. 이번 전체 공식 benchmark 미실행 자체를 Wave2의 차단 조건으로 삼지 않는다.

독립 모델 학습·설계는 계속할 수 있다. 다만 **현재 학습 전 성능 baseline은 미확정**이며 IRIS-Model은 수정하지 않았다.

## 재개

```powershell
Set-Location 'C:\Users\kwakm\Desktop\Cusor-Project\Project-IRIS-Light-main'
.venv\Scripts\python.exe -X utf8 docs/code-review/wave19-hotfix/phase-03/resume.py --execute
```

[재현·자원 gate·원본 경로](reproduction-resume.md), [MK1 평가 계약](pre-training-evaluation-contract.md), [프로필](baseline-profile.json), [manifest](evaluation-manifest.json), [문항 선택](selection.json), [결과JSONL](benchmark-results.jsonl), [summary](benchmark-summary.json).

전체 저장소 테스트, 전체 benchmark, KV 조합 재탐색, 학습/병합/원격 배포는 수행하지 않았다. `.tmp` 원본은 Git 밖에 있으므로 별도 백업이 필요하다.
