# 복구 후 초기 평가 결과

집계 시점: 2026-12-02T10:17:07.159552+09:00. 새 실행 **26/197개 기록**, 미실행 **171개**. 이전3개 기록의 SHA256은 그대로다. 총200개 표본의 실행 coverage만 연결하며, 이전 프로필과 점수는 합산하지 않는다.

**파일럿 부분 표본이며 전체 공식 점수가 아니다.** 모델·공식 소스·코드는 실행 중 동결했다. Smoke는 제외하고 점수가 없는 결과를0으로 채우지 않았다.

| Benchmark | Official Reference | Raw GPT-OSS 20B | IRIS GPT-OSS 20B | Difference | Coverage | Status |
|---|---|---|---|---|---|---|
| ifeval (prompt_strict) | 동일 조건 OpenAI 공식값 미확인; HF 자체 재현69.5%는 별도 조건 | 66.7% (3개 채점) | 100.0% (4개 채점) | 동일3개 +33.3%p | B 시도3, 채점3/541 / C 시도4, 채점4/541 | PARTIAL |
| bfcl (accuracy) | 동일 모델·High·revision 공개값 미확인 | 33.3% (3개 채점) | 33.3% (3개 채점) | 동일3개 +0.0%p | B 시도3, 채점3/5106 / C 시도4, 채점3/5106 | PARTIAL |
| tau2 (reward) | τ² v0.2.0; Tau-Bench 1 공개값과 다른 평가 | 50.0% (2개 채점) | 미채점 | 비교 가능한 동일 채점 문항 없음 | B 시도3, 채점2/278 / C 시도3, 채점0/278 | PARTIAL |
| swebench (resolved) | OpenAI High60.7%, 내부 scaffold/477 subset | 0.0% (2개 채점) | 0.0% (3개 채점) | 동일2개 +0.0%p | B 시도3, 채점2/500 / C 시도3, 채점3/500 | PARTIAL |

B/C 각 열은 해당 트랙의 유효 채점 집합이다. Difference는 **양쪽 모두 채점된 동일 문항만** 다시 골라 계산하므로, 결측이 있으면 두 열의 단순 차와 다를 수 있다. BFCL format_sensitivity는 별도 진단이며 공식 accuracy 집계에서 제외한다. BFCL 표본 평균을 leaderboard 종합점수로 환산하지 않는다.

공개 reference의 출처와 조건은 [기존 reference 기록](../official-reference.json), [기존 비교 보고서](../benchmark-analysis.md)에 있다. 공개값과 이 로컬 파일럿의 차이는 계산하지 않는다.

## 비용과 실행 한도

| Benchmark / Track | 평균 입력 토큰 | 평균 생성 토큰 | 평균 초 | 평균 모델 호출 | 평균 도구 호출 | 미채점 |
|---|---:|---:|---:|---:|---:|---:|
| bfcl / B | 639.33 | 428.67 | 8.85 | 1.00 | 0.00 | 0 |
| bfcl / C | 2909.75 | 921.75 | 16.04 | 2.00 | 1.00 | 0 |
| ifeval / B | 116.67 | 4102.33 | 29.74 | 1.00 | 0.00 | 0 |
| ifeval / C | 504.50 | 2413.50 | 20.71 | 1.00 | 0.00 | 0 |
| swebench / B | 40527.33 | 7115.00 | 75.94 | 7.67 | 7.00 | 1 |
| swebench / C | 1152.33 | 1115.33 | 56.14 | 1.00 | 0.00 | 0 |
| tau2 / B | 73864.00 | 9803.33 | 113.18 | 12.33 | 8.00 | 1 |
| tau2 / C | 54235.00 | 5419.33 | 64.29 | 10.00 | 8.00 | 3 |

입력·생성 평균은 usage가 있는 기록만의 평균이다. 도구/모델 호출과 시간은 저장된 시도 기록을 기준으로 한다. τ²의 Agent·simulator·judge 총량은 summary의 total_* 필드로 별도 제공한다. Context나 환경 차단이 빠른 실패라 평균 시간을 낮출 수 있으므로 성공 작업 속도로 해석하지 않는다.

## 실패와 보존

실패 유형: `{"MODEL": 12, "CONTEXT": 4, "SYSTEM": 1}`.

[전체200개 coverage](benchmark-coverage.json), [새 실행 JSONL](benchmark-results.jsonl), [요약 CSV](benchmark-summary.csv), [범주별·비용 상세 JSON](benchmark-summary.json), [동일 문항 비교와 무결성 감사](audit.json). 결과 파일은 메타데이터 사본이며 각 행의 raw_file/raw_sha256이 원본 결과를 가리킨다. 공식 checker 원문·모델 출력·도구 기록·Docker 로그는 `.tmp/iris-benchmark/runs/wave19-initial-02`에 보존한다.

[실패 책임 및 MK1 방향](../recovery-02/failure-training-direction.md). 도구 실행 성공과 업무 완료를 구분하며, 불필요한 호출이나 허위 완료를 검증 없이 자동 판정하지 않는다. 공식 benchmark 자료를 학습 데이터에 편입하지 않는다.
