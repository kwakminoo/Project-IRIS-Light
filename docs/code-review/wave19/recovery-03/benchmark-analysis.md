# 복구 후 초기 평가 결과

> **후속 감사:** BFCL C 단일 응답에서 첫 native callback만 채점기에 전달될 수 있었음이 확인됐다. 아래 BFCL 혼합 평균·Difference는 원래 checker 출력의 이력이며 IRIS 성능 비교 근거로 사용하지 않는다. 모델 오답으로만 귀속할 수 없다. 원본 결과는 변경하지 않았으며 [recovery-05 수정 및 검증](../recovery-05/README.md)을 참고한다.

집계 시점: 2026-12-02T12:49:14.274249+09:00. 새 실행 **87/171개 기록**, 미실행 **84개**. 이전29개 기록의 SHA256은 그대로다. 총200개 표본의 실행 coverage만 연결하며, 이전 프로필과 점수는 합산하지 않는다.

**파일럿 부분 표본이며 전체 공식 점수가 아니다.** 모델·공식 소스·코드는 실행 중 동결했다. Smoke는 제외하고 점수가 없는 결과를0으로 채우지 않았다.

| Benchmark | Official Reference | Raw GPT-OSS 20B | IRIS GPT-OSS 20B | Difference | Coverage | Status |
|---|---|---|---|---|---|---|
| ifeval (prompt_strict) | 동일 조건 OpenAI 공식값 미확인; HF 자체 재현69.5%는 별도 조건 | 93.3% (15개 채점) | 92.9% (14개 채점) | 동일14개 +0.0%p | B 시도15, 채점15/541 / C 시도14, 채점14/541 | PARTIAL |
| bfcl (accuracy) | 동일 모델·High·revision 공개값 미확인 | 22.2% (9개 채점) | 50.0% (8개 채점) | 동일8개 +25.0%p | B 시도15, 채점9/5106 / C 시도15, 채점8/5106 | PARTIAL |
| tau2 (reward) | τ² v0.2.0; Tau-Bench 1 공개값과 다른 평가 | 33.3% (9개 채점) | 33.3% (3개 채점) | 동일2개 +0.0%p | B 시도12, 채점9/278 / C 시도12, 채점3/278 | PARTIAL |
| swebench (resolved) | OpenAI High60.7%, 내부 scaffold/477 subset | 0.0% (2개 채점) | 미채점 | 비교 가능한 동일 채점 문항 없음 | B 시도2, 채점2/500 / C 시도2, 채점0/500 | PARTIAL |

B/C 각 열은 해당 트랙의 유효 채점 집합이다. Difference는 **양쪽 모두 채점된 동일 문항만** 다시 골라 계산하므로, 결측이 있으면 두 열의 단순 차와 다를 수 있다. BFCL format_sensitivity는 별도 진단이며 공식 accuracy 집계에서 제외한다. BFCL 표본 평균을 leaderboard 종합점수로 환산하지 않는다.

공개 reference의 출처와 조건은 [기존 reference 기록](../official-reference.json), [기존 비교 보고서](../benchmark-analysis.md)에 있다. 공개값과 이 로컬 파일럿의 차이는 계산하지 않는다.

## 비용과 실행 한도

| Benchmark / Track | 평균 입력 토큰 | 평균 생성 토큰 | 평균 초 | 평균 모델 호출 | 평균 도구 호출 | 미채점 |
|---|---:|---:|---:|---:|---:|---:|
| bfcl / B | 18405.57 | 3923.64 | 30.69 | 4.80 | 3.00 | 6 |
| bfcl / C | 17459.00 | 3027.14 | 31.81 | 6.00 | 4.20 | 7 |
| ifeval / B | 113.53 | 6414.00 | 44.11 | 1.00 | 0.00 | 0 |
| ifeval / C | 505.21 | 3382.00 | 27.38 | 1.00 | 0.00 | 0 |
| swebench / B | 27741.50 | 5580.50 | 65.66 | 5.00 | 4.00 | 0 |
| swebench / C | 50276.00 | 1038.00 | 59.30 | 10.50 | 10.50 | 2 |
| tau2 / B | 78978.58 | 12085.08 | 144.63 | 13.00 | 6.50 | 3 |
| tau2 / C | 46912.27 | 6688.18 | 93.53 | 7.00 | 4.58 | 9 |

입력·생성 평균은 usage가 있는 기록만의 평균이다. 도구/모델 호출과 시간은 저장된 시도 기록을 기준으로 한다. τ²의 Agent·simulator·judge 총량은 summary의 total_* 필드로 별도 제공한다. Context나 환경 차단이 빠른 실패라 평균 시간을 낮출 수 있으므로 성공 작업 속도로 해석하지 않는다.

## 실패와 보존

CONTEXT의 세부 단계는 audit.json의 context_stages에 있다. 사전 입력 예약 초과와 응답 usage 기준 예약 초과를 구분한다. 이 분류를 Windows RAM 부족 또는 실제 서버 context overflow와 같은 뜻으로 사용하지 않는다.

audit.json의 tool_repetition_observations는 같은 작업 안에서 같은 도구·인자를 반복한 횟수와 반환값까지 같은 반복 횟수다. 확인·재시도가 필요할 수도 있으므로 이를 불필요한 호출 빈도라고 단정하지 않는다. 불필요 여부의 확정률은 UNVERIFIED다.

실패 유형: `{"MODEL": 24, "CONTEXT": 23, "ENVIRONMENT": 2, "SYSTEM": 1}`.

[전체200개 coverage](benchmark-coverage.json), [새 실행 JSONL](benchmark-results.jsonl), [요약 CSV](benchmark-summary.csv), [범주별·비용 상세 JSON](benchmark-summary.json), [동일 문항 비교와 무결성 감사](audit.json). 결과 파일은 메타데이터 사본이며 각 행의 raw_file/raw_sha256이 원본 결과를 가리킨다. 공식 checker 원문·모델 출력·도구 기록·Docker 로그는 `.tmp/iris-benchmark/runs/wave19-initial-03`에 보존한다.

[실패 책임 및 MK1 방향](../recovery-02/failure-training-direction.md). 도구 실행 성공과 업무 완료를 구분하며, 불필요한 호출이나 허위 완료를 검증 없이 자동 판정하지 않는다. 공식 benchmark 자료를 학습 데이터에 편입하지 않는다.
