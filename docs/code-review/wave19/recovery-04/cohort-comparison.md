# 실행별 비교 — 점수 합산 없음

2026-12-02T12:16:28.845708+09:00: 총200개 중 152개 기록, 48개 NOT_RUN. 이전116개 원본hash 일치. 이 표의 각 행은 독립된 코드/프로필 집합이다.

| Benchmark / Run | Official Reference | Raw GPT-OSS 20B | IRIS GPT-OSS 20B | Difference | Coverage | Status |
|---|---|---|---|---|---|---|
| ifeval initial-01 | 동일 조건 OpenAI 공식값 미확인 | 100.0% (1개) | 100.0% (1개) | 동일1개: +0.0%p | B기록1, 채점1/541 / C기록1, 채점1/541 | PARTIAL |
| bfcl initial-01 | 동일 모델·High·revision 공개값 미확인 | 미채점 | 미채점 | 비교 가능한 동일 채점 문항 없음 | B기록1, 채점0/5106 / C기록0, 채점0/5106 | PARTIAL |
| ifeval initial-02 | 동일 조건 OpenAI 공식값 미확인 | 66.7% (3개) | 100.0% (4개) | 동일3개: +33.3%p | B기록3, 채점3/541 / C기록4, 채점4/541 | PARTIAL |
| bfcl initial-02 | 동일 모델·High·revision 공개값 미확인 | 33.3% (3개) | 33.3% (3개) | 동일3개: +0.0%p | B기록3, 채점3/5106 / C기록4, 채점3/5106 | PARTIAL |
| tau2 initial-02 | τ² v0.2.0; Tau-Bench 1과 다름 | 50.0% (2개) | 미채점 | 비교 가능한 동일 채점 문항 없음 | B기록3, 채점2/278 / C기록3, 채점0/278 | PARTIAL |
| swebench initial-02 | OpenAI High60.7%, 내부477 subset/scaffold | 0.0% (2개) | 0.0% (3개) | 동일2개: +0.0%p | B기록3, 채점2/500 / C기록3, 채점3/500 | PARTIAL |
| ifeval initial-03 | 동일 조건 OpenAI 공식값 미확인 | 93.3% (15개) | 92.9% (14개) | 동일14개: +0.0%p | B기록15, 채점15/541 / C기록14, 채점14/541 | PARTIAL |
| bfcl initial-03 | 동일 모델·High·revision 공개값 미확인 | 22.2% (9개) | 50.0% (8개) | 동일8개: +25.0%p | B기록15, 채점9/5106 / C기록15, 채점8/5106 | PARTIAL |
| tau2 initial-03 | τ² v0.2.0; Tau-Bench 1과 다름 | 33.3% (9개) | 33.3% (3개) | 동일2개: +0.0%p | B기록12, 채점9/278 / C기록12, 채점3/278 | PARTIAL |
| swebench initial-03 | OpenAI High60.7%, 내부477 subset/scaffold | 0.0% (2개) | 미채점 | 비교 가능한 동일 채점 문항 없음 | B기록2, 채점2/500 / C기록2, 채점0/500 | PARTIAL |
| ifeval initial-04 | 동일 조건 OpenAI 공식값 미확인 | 88.9% (9개) | 87.5% (8개) | 동일8개: -12.5%p | B기록9, 채점9/541 / C기록9, 채점8/541 | PARTIAL |
| bfcl initial-04 | 동일 모델·High·revision 공개값 미확인 | 33.3% (6개) | 33.3% (6개) | 동일6개: +0.0%p | B기록9, 채점6/5106 / C기록9, 채점6/5106 | PARTIAL |

각 B/C 열은 그 트랙의 유효 채점 집합 평균이다. Difference는 동일 run 안에서 양쪽 모두 채점된 문항만의 차이다. 결측 때문에 두 열의 단순 차와 다를 수 있다. 서로 다른 run 사이의 점수 차이는 IRIS 개선 효과로 해석하지 않는다.

BFCL의 format_sensitivity6개 track-task는 비채점 진단이며 공식 accuracy에서 제외한다. 기록 수에는 포함한다. 이 표본 평균은 범주 가중 leaderboard 종합점수가 아니다. CONTEXT/ENVIRONMENT/SYSTEM/PROVIDER의 score=null은0점으로 변환하지 않았다.

공개 reference 조건과 출처는 [공식 reference 기록](../official-reference.json)에 있다. HF IFEval 재현값69.5%는 OpenAI 공식값이 아니며 이 로컬 조건과 다르다. 공개값과의 수치 차이를 계산하지 않는다.

범주별 성능·토큰·시간·호출 비용은 각 실행의 benchmark-summary.json/CSV와 분석에 있다: [initial02](../recovery-02/benchmark-analysis.md), [initial03](../recovery-03/benchmark-analysis.md), [initial04](benchmark-analysis.md). 동일한 요청도 seed 결정론이 입증되지 않았으므로 재현성 한계를 유지한다.

SWE 작업 지시와 C의 context 선택 편향, 허위 완료 및 불필요한 호출의 미검증 범위는 [남은 범위 감사](../recovery-03/remaining-audit.md)와 [실패 책임 분석](failure-training-direction.md)에 기록했다.
