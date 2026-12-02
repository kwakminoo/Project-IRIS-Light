# 복구 후 최종 진입 조건

2026-12-02. **IMPLEMENTATION_READY=PASS / PILOT_READY=PASS(11436 복구 프로필) / FORMAL_READY=BLOCKED.** 실행 완료와 모델 점수 통과는 별개다.

| 검사 | 상태 | 증거와 한계 |
|---|---|---|
| F01 Runtime | PASS | [실제 reload·장문·도구 검사](../recovery-02/runtime-gate.json), [파서 회귀](../recovery-02/parser-after.txt). 로컬 수정 Ollama0.40.15-iris-parser1에서 검증. 설치된 원본11434는 수정하지 않음. |
| F02 Native Agent | PASS | [파일 읽기·수정·명령 검증](../recovery-02/runtime-gate.json), [실제 native callback B/C 왕복](../recovery-03/native-live-gate.json). 업무 완료를 응답 문장만으로 인정하지 않음. |
| F03 Context/IDE | PARTIAL | [관련 코어69개](core-checks.txt). 실제 IDE 화면은 미확인. 32768 context, 생성16384, 안전여유1024의 예약 한도를 유지. |
| F04 Parity / isolation | PASS(검증한 계약) | B/C 동일 model digest·Provider·High·context·생성예산·문제별 제한. C는 기존 IRIS Core. [프로필](initial-profile.json), [격리와 경계 검사](../recovery-03/core-checks.txt). |
| BFCL Java/JS | PASS(수정 경로) | [수정 전 실패](language-before.txt), [정답·오답4개](language-after.txt), [실제 B/C4개](language-live.jsonl). 전체 범주 지원을 의미하지 않음. |
| SWE 공식 grading | PASS(실행 경로) | [공식 Linux B/C smoke](../recovery-02/swe-smoke.log). 실제 resolved0을 성공 점수로 해석하지 않음. |
| Formal sampling | BLOCKED | 동결 프로필의 seed_backend_verified=false, other_sampling_status=unverified, run_budget_source=pilot_runner, formal_ready=false. 적용 증거 없이 값을 true로 바꾸지 않음. |

페이지 파일 변경·재부팅은 사용자가 수행했다. 복구 시 Commit limit 약79GiB를 관측했고, 사용자 모델 설치나 GPU 드라이버를 교체하지 않았다. 실행 중 각 결과의 resources/GPU 관측을 남긴다. 메모리 여유의 순간 값은 장기 보장이 아니다.

파서 패치는 malformed tool JSON을 원문 content로 돌려주며 해당 명령을 실행하거나 인자를 고쳐주지 않는다. 이때 HTTP500 방지와 모델의 도구 호출 정확성은 서로 다른 판정이다. 10:04:54의 취소 HTTP500은 [소유 runner 중지 이력](../recovery-02/checkpoint-stop.json)과 연결한다.

실행 도중 발견한 어댑터 결함은 이전 결과에 SYSTEM/score=null로 남겼다. 각 수정은 회귀 검사 후 새 코드 식별자와 새 run으로 시작했다. 공식 전체 평가를 위해서는 sampling 적용 증거, 남은 범주 환경 및 전체 실행 규모에 맞는 별도 운영 창이 필요하다. 이 보고서는 full gate를 완화하지 않는다.
