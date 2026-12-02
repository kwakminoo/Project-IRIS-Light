# Wave 1.9 실제 평가 결과 — 2026-12-02

**초기 표본 완료 아님.** 사전 확정한 100문제 × B/C = 200회 중 3개 결과가 저장됐다. IFEval 동일 1문항의 B/C는 공식 채점 통과, BFCL 비채점 format 진단의 B는 Provider HTTP 500, 나머지 197회는 NOT_RUN이다. 반복된 도구 파서 오류로 PILOT_READY를 BLOCKED로 정정했다. 전체 평가는 NOT_RUN이다. 초기 실행 자체는 134.21초였고, 7시간 상한을 소진해 멈춘 것이 아니다.

## 비교표

| Benchmark | Official Reference | Raw GPT-OSS 20B | IRIS GPT-OSS 20B | Difference | Coverage | Status |
|---|---|---|---|---|---|---|
| IFEval | 동일 조건 OpenAI 공식값 미확인. HF 자체 재현 Strict prompt 69.5±1.9%는 참고만 가능 | Strict/Loose prompt 모두 1/1; instruction 모두 1/1 | Strict/Loose prompt 모두 1/1; instruction 모두 1/1 | 동일 1문항에서 0%p | 트랙별 1/30 초기 목표, 1/541 전체 | PARTIAL |
| BFCL V4 | 대응 모델·High·revision 공개값 미확인 | 공식 scoring 0건. format 진단 1건 Provider 실패, 점수 null | NOT_RUN | N/A | scoring 0/5,106, diagnostic 시도 B 1/5,200. 초기 50개 중 scoring 47 + diagnostic 3 | BLOCKED |
| τ²-bench v0.2.0 | 모델 카드의 Tau-Bench 1 점수는 이 평가의 reference가 아님 | NOT_RUN | NOT_RUN | N/A | 초기 0/15, 전체 0/278 (airline50/retail114/telecom114) | NOT_RUN |
| SWE-bench Verified | OpenAI 20B High 60.7%, 내부 scaffold/477 subset | NOT_RUN | NOT_RUN | N/A | 초기 0/5, 전체 0/500. 앞선 smoke에서 자원 gate 차단 | BLOCKED |

IFEval 참고는 [Hugging Face의 자체 평가](https://huggingface.co/blog/welcome-openai-gpt-oss)이며 OpenAI 공식 측정으로 표시하지 않는다. SWE와 Tau의 공개 조건은 [OpenAI 모델 카드](https://deploymentsafety.openai.com/gpt-oss), BFCL reference 확인 범위는 [공식 leaderboard](https://gorilla.cs.berkeley.edu/leaderboard.html)와 [official-reference.json](official-reference.json)에 기록했다. 공개값과 여기의 1문항 관측 사이에 성능 차이를 계산하지 않는다.

원본 [benchmark-results.jsonl](benchmark-results.jsonl), [JSON](benchmark-results.json), [summary CSV](benchmark-summary.csv), [summary JSON](benchmark-summary.json), [200회 실행 coverage](benchmark-coverage.json)를 함께 제공한다. 완료 레코드는 PASS/FAIL/BLOCKED 모두 그대로 보존한다. NOT_RUN은 실제 수행한 실패나 0점이 아니다.

## 동일 IFEval 문항의 비용

| 지표 | B | C |
|---|---:|---:|
| 공식 prompt Strict / Loose | 1 / 1 | 1 / 1 |
| 공식 instruction Strict / Loose | 1/1 / 1/1 | 1/1 / 1/1 |
| 실제 입력 토큰 | 96 | 487 |
| 실제 생성 토큰 | 13,976 | 4,110 |
| 모델 호출 | 1 | 1 |
| 도구 호출 | 0 | 0 |
| 전체 작업 시간 | 94.15초 | 31.81초 |
| 모델 요청 시간 | 92.12초 | 26.78초 |
| finish_reason | stop | stop |

C가 이 한 문항에서 더 적은 생성 토큰과 시간을 사용했다. 단일 관측이고 seed 결정론이 입증되지 않아 일반적인 속도·정확도 우위를 주장할 수 없다. BFCL 오류 요청은 usage를 받지 못해 입력·생성 토큰이 unknown이다. 이를 0으로 대체하지 않았다. Agent와 simulator/judge가 모두 실행되는 경우 원본 결과는 역할별 호출과 total 사용량을 별도로 기록한다.

## 범주와 실패 분포

초기 채점 범주는 IFEval `change_case:capital_word_frequency` 한 종류뿐이다. B/C 각 1개 성공이다. BFCL `format_sensitivity` B 1회는 Provider 실패다. 초기 전체의 infrastructure failure는 PROVIDER 1회, execution-limit failure는 0회다. Context overflow 0/3이라는 수치를 장문 안정성으로 해석하면 안 된다. 197회는 실행하지 않았다.

초기 plan은 IFEval 30개를 25개 주범주에 층화하고, BFCL 50개를 23개 범주에 분산했다. τ²는 세 도메인 각각 5개, SWE는 다섯 repository 각각 1개다. [initial-selected-ids.json](initial-selected-ids.json)은 첫 추론 전에 저장됐다. BFCL에는 web search와 vector memory 미준비 범주도 남아 있다. 결과가 나쁘거나 실행 불가라는 이유로 표본을 교체하지 않았다. BFCL 부분 표본의 평균을 공식 leaderboard 종합점수로 환산하지 않는다.

## Smoke: 실행 증거이며 성능 표본 아님

총 43개 smoke 레코드가 있다(원기록 PASS12/FAIL13/BLOCKED18). 이는 여러 코드·평가 버전의 진단 이력이며 성공률을 계산할 모집단이 아니다. 원기록의 잘못된 분류와 점수는 [smoke-audit.json](smoke-audit.json)에서 정정하고 원본은 덮어쓰지 않았다. [smoke-observations.jsonl](smoke-observations.jsonl)에 각 raw 파일 경로, 소스·코드 버전, 점수와 비용을 연결했다.

| 진단 | 관측 | 한계 |
|---|---|---|
| IFEval | 실제 B/C 최종 답변을 공식 Strict/Loose로 채점 | 동일 요청 hash가 다른 출력·점수를 보인 이력 보존. 가장 좋은 smoke만 선택하지 않음 |
| BFCL simple Python | 어댑터 수정 후 B/C 공식 accuracy 1 | smoke02의 C=0은 내부 검색 호출을 답안으로 취급한 시스템 오류이므로 무효 |
| BFCL multi-turn (`smoke05`) | B accuracy1, C accuracy0; 모델 호출 B6/C9, 도구 B4/C7 | 1개 진단 사례, 초기 평가에 포함하지 않음 |
| BFCL memory (`smoke05`) | B context limit, C Provider parser500 | 미채점; 0점 아님 |
| τ² airline/retail (`smoke05`) | B 각각 reward0; C 각각 Provider/context 차단 | 같은 로컬 20B simulator 조건. C 점수 없음 |
| τ² telecom (`smoke06→07`) | grant 연결 오류 수정 후 C official reward1, Agent11/Simulator11 호출 | B smoke06 빈 응답은 MODEL 실패·reward 없음. B/C 성능 차이로 환산 불가 |
| SWE | Docker Linux 접근 확인, 자원 gate에서 B/C 중단 | 모델 patch 생성과 공식 Docker test 실행은 NOT_RUN |

smoke01–04의 Tau 실행은 최신 τ-bench 2.0을 잘못 선택한 진단이었다. 요청한 τ²-bench v0.2.0 결과에 포함하지 않는다. smoke01의 기본 외부 judge 경로는 인증 실패했으며 유효 평가가 아니다. 현재 구현은 모델 역할을 명시적으로 로컬에 고정하고 외부 socket 접속을 거부한다. 과거 오류를 숨기거나 유효 로컬 결과로 바꾸지 않았다.

## 도구 효율과 완료 검증

초기 IFEval에는 도구가 없어 불필요한 도구 호출 빈도와 업무 완료 검증률을 측정할 수 없다. IRIS 내부 검색·설명 호출은 의도된 프로토콜 비용이며 존재만으로 불필요하다고 분류하지 않는다. 실제 잘못된 인자·반복 조회 사례는 별도 진단 분석에 남겼다. 자동으로 “불필요”를 판정하는 임의 채점기를 만들지 않았다.

도구 성공/실패 카운터에도 범위 제한이 있다. BFCL은 실행 반환 문자열의 `error`/`traceback` 접두사를 감지하고, Tau는 실행 예외를 감지한다. 따라서 정상 반환된 JSON 안의 도메인 `error`는 성공으로 집계될 수 있다. 이 카운터를 업무의 의미적 성공률로 해석하지 않는다. 예를 들어 BFCL multi-turn C smoke의 JSON 경로 오류는 원본 반환값에 남지만 실패 카운터에 모두 반영되지 않았다. 공식 최종 점수는 별도 공식 checker가 결정했다. 고정 실행의 원본을 고치지 않았으며 범주별 반환 오류 집계 보강을 후속 adapter 검증으로 남겼다.

합성 파일 수정 작업은 B/C 모두 변경 후 실제 명령 검사를 통과해 그 사례에서 허위 완료는 없었다. 공식 reward0만으로 허위 완료라고 결론 내리지 않는다. SWE가 실행되지 않았고 초기 표본이 극히 작아 일반적인 허위 완료율·작업 검증 성능은 UNVERIFIED다. [실패 책임 및 MK1 학습 방향](failure-training-direction.md)에 시스템·모델·Provider·어댑터를 분리했다.
