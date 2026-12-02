# BFCL 단일 응답의 전체 native 제출 묶음 보존

> 완료: 초기200개 기록 확보, NOT_RUN0. [최종 인수인계](final-handoff.md), [실행별 비교](cohort-comparison.md), [무결성 및 no-op resume](resume-verified.json). 정식 전체 평가는 BLOCKED/NOT_RUN이다.

2026-12-02 KST. 최종 감사에서 발견한 어댑터 결함을 수정했다. initial04를66개 완료 기록에서 STOP 체크포인트로 종료했고 진행 중 요청은 취소하지 않았다. 이전 총182개 결과를 보존하고12:43 KST에 남은18개만 initial05로 시작했다.

## 원인과 영향

공식 BFCL 단일 응답 driver는 모델 응답 한 번을 받아 즉시 AST/relevance 채점으로 넘어간다. 대화형 driver는 도구 결과를 돌려주고 다음 호출을 받는다. recovery03의 native 경계 수정은 실제 callback마다 한 호출씩 전달하므로, 단일 응답 항목에서는 첫 callback 이후 나머지 묶음이 잘릴 수 있었다.

initial03/04의 BFCL C 단일 응답 점수는 이 전달 결함의 영향을 배제할 수 없다. 원본 status/score는 그대로 두고 메타데이터 사본에 measurement_caveat를 추가했다. 이 경로가 섞인 과거 BFCL 평균·Difference로 IRIS의 우열을 주장하지 않는다. 과거 문항을 다시 답하거나 재채점하지 않았다. IFEval, τ², SWE 및 BFCL 대화형 경로는 이 단일 응답 수집 결함의 범위가 아니다.

## 최소 수정

단일 응답 BFCL C에서 실제 native 검증·grant·normalization을 통과한 제출 callback을 모두 모은다. 제출 callback마다 도구 예산을 소비하고 submission_only로 기록하지만, 가상 업무 도구를 실행한 것으로 세지 않는다. 다음 모델 요청 경계에서 전체 제출 묶음을 공식 checker에 돌려주고 worker를 닫는다. 추가 모델 호출은 시작하지 않는다.

수집 과정의 execution=not_performed 응답은 다음 모델 추론에 전달되지 않는다. 모델이 한 호출만 제출하고 결과를 기다리면 한 호출 그대로 채점한다. 추가 정답 호출을 만들어주지 않는다. 대화형 BFCL/τ²의 실제 도구 실행과 결과 반환 방식은 유지한다. 별도 Agent나 native envelope parser를 추가하지 않았다.

## 검증

- [실패 회귀](submission-before.txt) → [단일 응답·기존 native 검사](submission-after.txt).
- [공식 checker 수정 전](official-before.txt): 두 올바른 제출 중 첫 호출만 받아 accuracy0. [수정 후](official-after.txt): 두 제출을 받아 정답1/오답0.
- [관련 코어60개](core-checks.txt), [최종 gate 회귀9개](final-gate-core-checks.txt): 모두 통과. malformed envelope가 capture 경계로 새지 않는 검사와 Provider 검증/추론/예산 소비 전에 멈추는 검사 포함.
- [Java/JavaScript 정답·오답4개](language-after.txt): 기존 수정 회귀 통과.
- [실제 로컬 모델 B/C](submission-live.jsonl): 모두 accuracy0. C는 실제 제출1개·모델1회이며 Provider 오류 없이 종료했다. 최초 진단 assertion은 정답1을 기대하여 실패했지만 이는 모델 정답 여부와 런타임 경계를 혼동한 조건이었다. 원본 실패 로그와0점을 보존했고 더 좋은 답을 얻으려고 재시도하지 않았다. [해석 기록](live-outcome-review.json).
- [실제 IRIS worker의 고정 Provider 응답 replay](native-replay.jsonl): native 검증을 거친 제출2개를 모두 수집해 공식 accuracy1, 응답1회 후 추가 Provider 호출 없음. 이 검사는 실제 모델 추론이 아니며100/10 토큰은 합성 메타데이터다. 성능 표본이나 실측 비용에 합치지 않는다.

이로써 소프트웨어 경계 검증과 실제 모델 실패를 분리했다. [재현 가능한 합성 검사](verify-submission-contract.py), [동결 프로필](initial-profile.json), [이전hash 및 남은 선택](continuation-plan.json), [실행 로그](initial.log).

## 실행 계약과 한계

코드 hash `f99df514ef5d9ad24b4340b0bfb21cbef1d6519e528eb1f816e2ff2dee3910d6`. 같은11436 로컬 수정 Ollama·model digest·context32768·generation16384·High·압축off·직렬 추론 조건이다. 새 run의 누적 예산7200초와15:45 KST 종료 예약, 전체 운영 상한15:58 KST를 유지한다. **PILOT_READY=PASS(복구 프로필), FORMAL_READY=BLOCKED.**

[Ollama·메모리·Linux SWE 복구](../recovery-02/README.md), [Java/JS 채점 수정](../recovery-04/README.md), [Wave1.8 진입 gate](../recovery-04/entry-gate.md), [SWE scaffold와 미검증 범위](../recovery-03/remaining-audit.md), [실패 책임과 MK1 방향](failure-training-direction.md). 원래 설치 Ollama11434는 수정하지 않았다.

원본 checker·응답·도구·모델 patch·Docker 로그는 `.tmp/iris-benchmark/runs`에 보존한다. Git에 포함하지 않았으므로 별도 백업이 필요하다. 이 복구는 이전 결과의 한계를 없애지 않으며 전체 공식 평가 완료나 일반 성능 향상을 의미하지 않는다.
