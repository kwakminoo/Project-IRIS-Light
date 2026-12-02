# 남은 범위와 해석 감사

## 고정 입력 예산

context32768에서 생성16384와 여유1024를 예약한다. C의 시스템 지시·도구 schema·대화도 입력 예산에 들어간다. 따라서 CONTEXT는 이 프로필의 실제 실행 한도이며 공식 오답0이 아니다. 사전 추정은 공통 보수적 문자 길이 기반이고 실제 usage도 별도 검증한다. 차단이 집중된 트랙의 유효 채점 평균은 선택 편향을 포함하므로 전체 수행 성공률로 해석하지 않는다.

## SWE 작업 지시의 한계

현재 고정 데이터의 prompt는 공식 `problem_statement` 원문이다. `run_command`에는 격리된 `/testbed` 작업공간과 사용법을 알려 주지만, 별도의 명시적 “저장소 파일을 수정하고 검증하라” 코딩 scaffold 지시를 추가하지 않았다. 일부 모델 응답이 설명·업그레이드 권고·패치 제안으로 종료된 것을 관측했다. 따라서 resolved0을 모델의 순수 코드 수정 능력만의 문제로 귀속할 수 없다. 이 최소 scaffold 선택과 task framing도 실험 조건이다.

결과를 본 뒤 prompt를 바꿔 같은 문항 점수를 올리는 재평가는 하지 않는다. 후속 실험에서는 공통 작업 계약을 먼저 명시·동결하고 별도 run/독립 표본으로 평가해야 한다. OpenAI 내부 coding scaffold의 공개 점수와 직접 비교할 수 없다.

채점된 SWE 최종 답변을 확인했으나 “이미 저장소를 수정하고 검사까지 성공했다”는 명백한 허위 완료를 이 표본에서 확정하지 않았다. 제안된 코드와 실제 적용을 구분하고 patch 크기·공식 test 결과를 원본 증거로 보존한다. 일반적인 허위 완료율은 UNVERIFIED다. Flask B의 마지막 잘못된 도구 body는 로컬 파서가 그대로 content로 돌려준 사례이며 실행된 수정으로 인정하지 않는다.

## 어댑터 및 정식 평가

- BFCL web search/vector memory는 이 로컬 전용 경계에서 필요한 환경이 준비되지 않아 ENVIRONMENT/BLOCKED다. 표본을 다른 문항으로 바꾸지 않는다.
- τ²의 사용자 simulator/judge도 같은 로컬20B다. 공식 reward 함수와 공개 cloud-model 결과의 조건이 같다는 뜻은 아니다.
- seed의 실제 backend 적용·결정론과 나머지 sampling defaults의 정식 증거는 frozen profile에서 미검증이다. FORMAL_READY=false를 유지한다.
- 실제 IDE 화면 검증은 하지 않았다. 관련 결정론적 context/UI/terminal/sidecar 회귀는69개 관련 검사에 포함됐다.
- 내부 도구 호출의 업무 성공과 불필요 여부를 자동 단정하지 않는다. 명시적 오류·중복 실행 관측과 공식 업무 점수는 별개다.

코드·프로필이 다른 initial01/02/03의 점수는 합산하지 않는다. 모든 사전 선택 track-task의 실행 coverage만 연결한다. initial02의 SYSTEM 실패와 취소된 미완료 호출도 지우지 않는다. 공식 benchmark의 문제·정답·trajectory는 학습 자료로 사용하지 않는다. QLoRA, 원격 push, 배포, 사용자 프로세스 종료는 수행하지 않았다.
