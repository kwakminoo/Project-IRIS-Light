# Wave 1.9 Revalidation — Phase 02 진입 판정

2026-12-03 KST. **GO** — 이번 고정 로컬 프로토콜의 벤치마크 실행 준비 판정이다. Phase 02 본측정은 실행하지 않았다.

## 진입 조건

| 조건 | 결과 |
|---|---|
| 실제 런타임 | 131072 context / 입력110592 / 생성16384 / 안전4096, High, Q8 K/V, FA ON, parallel1; 실행 전후 확인 |
| τ² 3개 공식 채점 | 3/3 |
| SWE 3개 공식 채점 | 3/3 |
| 원본 점수/근거 | 개별 item, 호출 ledger, 공식 stdout/stderr, τ² 최종 상태, SWE patch/prediction/report/test output 보존 |
| 실패 구분 | MODEL_FAIL 6, PASS/SYSTEM_FAIL/EVALUATOR_FAIL/ENV_FAIL/TIMEOUT/INVALID 각각 0; 미측정을 0점으로 치환하지 않음 |
| 실행 조건 고정 | 소스 `63a06b5272082b501cb2aea06799c0c4ee51174cfc5de9958428e9b5ea306e95`, 설치 슬롯/manifest, 실제 runtime 실행 전후 일치 검사 |
| 필수 회귀 | 실패 재현 후 35 passed; Phase 03 재개 전 관련 80 passed; 정상 설치기의 실제 GPT-OSS 응답 검사 통과 |
| 평가 우회 없음 | 공식 소스·정답·채점 변경 없음. 문제별 규칙/강제 도구/학습/다른 모델 미도입 |

모든 문제의 0점은 그 자체로 진입 차단 사유가 아니다. 공식 평가가 끝났는지와 유효한 실패 원인을 기준으로 판정한다. 개별 결과와 실제 측정 수치는 [03_PREFLIGHT_RESULTS.md](03_PREFLIGHT_RESULTS.md)에 있다.

## 수정 범위

| 파일 | 이유 |
|---|---|
| `iris/benchmark/runner.py` | 공식 worker stdout/stderr 보존, 빈 오류도 오류 key로 처리 |
| `iris/benchmark/native_driver.py` | 응답 큐 대기 만료를 명시적 TimeoutError로 전달 |
| `iris/benchmark/swe_adapter.py` | Linux evaluator 로그 보존, 통제된 모델 한도 종료에도 추출 성공한 실제 patch를 공식 채점 |
| `tests/test_wave19_revalidation.py` | 위 경계의 성공/실패/빈 오류/timeout/부분 patch 회귀 11개 |
| `docs/code-review/wave19-revalidation/` | 네 보고서, 최초/재개 profile 및 고정 selection |

동시에 진행된 Model-driven Phase 02/03의 사용자 변경은 되돌리거나 이번 측정 수정으로 합산하지 않았다. 정상 설치기를 통한 새 Core 활성화는 수행했고 이전 슬롯은 복구 슬롯으로 남겼다.

## 수행한 검증과 근거

- 평가 출력 보존: 4개 실패 재현 → 관련 39 passed (`stage02-red/green.*`).
- timeout/빈 오류/부분 patch 채점: 각각 실패 재현 (`timeout-red.*`, `empty-error-red.*`, `partial-grade-red-tools.*`) → 관련 35 passed (`recovery-green.*`).
- 재개 전 benchmark/core/native/adapter + Model-driven completion 관련 6개 파일: 80 passed (`resume-focused.*`, 7.63초). 이전 수와 중복되므로 합산하지 않는다.
- 설치 import/Sidecar ready/실제 로컬 marker 응답 → 슬롯 활성화, vendor manifest 일치 (`install-resumed.log`, `installed-core-resumed.json`).
- 같은 6개 실제 추론 + 공식 채점, τ² 공식 최종 상태 재생 검증, 실행 후 source/runtime audit. 변경 범위 `git diff --check` 통과.

## 최종 잔여 작업 및 적용 한계

- 최종 6개 실행에서 확인된 잔여 측정 장애는 없다. 다른 문제/전체 데이터셋까지 장애 부재를 일반화하지 않는다.
- τ²는 공식 UserSimulator/Orchestrator/평가기와 기존 로컬 GPT-OSS 사용자 연결을 사용한다. 기본 GPT-4.1/temperature0 프로토콜 또는 공식 리더보드 동등성을 주장하지 않는다. 클라우드 사용 금지 조건을 유지했다.
- seed backend 결정론과 전체 sampling 동등성은 미검증이다. 기존 `formal_ready=false`와 `--allow-pilot`을 유지했으며 공식 전체 평가 gate를 우회하거나 해제하지 않았다. 이 GO가 formal leaderboard 모드 허가를 뜻하지 않는다.
- Model-driven Phase 04의 전체 제품 시나리오·GUI 재시작·실제 이메일/MCP 서비스 검증은 이번 벤치마크 준비 범위 밖이다. 이번에 검증한 것은 새 Core/Sidecar의 실제 로컬 실행과 이 여섯 문제다.
- 원본 `.tmp/iris-benchmark/` artifact는 git 밖에 있으므로 결과 재현/검토가 끝날 때까지 보존해야 한다. source snapshot과 SHA256을 함께 남겼다.

전체 회귀·BFCL/IFEval 추론·전체 데이터셋·다른 모델·학습·정답률 개선·추가 리팩터링은 생략했다. Phase 01에서 종료한다.
