# 복구 후 진입 게이트

2026-12-02 KST. 초기 실행 시작 시점 판정은 **IMPLEMENTATION_READY=PASS / PILOT_READY=PASS(이 로컬 복구 프로필) / FORMAL_READY=BLOCKED**다.

| 항목 | 상태 | 근거와 범위 |
|---|---|---|
| F01 Runtime | PASS(복구 프로필) | 별도 Ollama `0.40.15-iris-parser1`, 11436에서 두 차례 reload와 도구 round trip, 실제 context32768, 긴 입력 최종 답 검증. 설치된 원본 Ollama 전체가 고쳐졌다는 의미는 아님. |
| F02 Native Agent | PASS | B/C 파일 읽기→합계 수정→실제 명령 검증 통과. B4회/C5회 모델 호출, 업무 도구 각3회. C 첫 호출은 generation16384 length 종료 후 같은 예산 안에서 이어갔다. |
| F03 Context/IDE | PARTIAL | 기존 context/UI/terminal/sidecar 회귀를 포함한 관련68개 검사 통과. 실제 IDE 화면은 미확인. |
| F04 Parity/isolation | PASS(관측 계약) | 같은 digest, context, High, generation16384, compression off. B/C 공통 Provider와 예산, C는 기존 설치 IRIS Core 사용. 새 run 동결 후 평가. |
| SWE 실제 채점 | PASS(경로) | 고정 Linux 공식 harness에서 B/C 모두 completed=true. 둘 다 모델 실패 resolved0이며 점수 성공을 뜻하지 않음. |
| Formal sampling | BLOCKED | seed123 전달은 확인했으나 백엔드 적용/결정론이 미검증. 나머지 sampling defaults도 frozen profile에서 unverified. formal_ready=false를 그대로 유지. |

회귀 검증은 [68개 검사](core-checks-swe.txt), 실제 모델 검증은 [runtime-gate.json](runtime-gate.json), 파서는 [실패](parser-before.txt)→[통과](parser-after.txt), SWE는 [실측 로그](swe-smoke.log)에 있다. 전체 검사를 변경 없이 반복하지 않는다.

메모리 복구는 사용자가 직접 페이지 파일을 초기32768MB/최대49152MB로 변경하고 재시작한 뒤 확인했다. 이미지 준비 후 WSL 파일 캐시를 한 차례 회수했고, 초기 시작 시 RAM 약22GiB/Commit 여유 약34GiB를 관측했다. 평가 전 각 항목의 자원·GPU 상태를 원본 결과에 남긴다. 순간 관측값을 항상 보장되는 여유로 표현하지 않는다.

이전 `wave19-initial-01`의 Provider 실패는 보존한다. 같은 요청을 더 좋은 점수가 나올 때까지 반복하지 않으며, 복구 후 아직 시도하지 않은197개만 새 run에서 진행한다. [계획](continuation-plan.json).
