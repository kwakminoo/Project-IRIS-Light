# Wave 1.8 Final Entry Gate

> 최신 판정은 [recovery-04 진입 게이트](recovery-04/entry-gate.md)다. 아래는 최초 차단 당시의 이력이다.

2026-12-02 KST 최종 판정: **IMPLEMENTATION_READY=PASS, PILOT_READY=BLOCKED, FORMAL_READY=BLOCKED.** 구현·합성 실행 검증과 실제 평가의 안정성은 별개다.

| Gate | 판정 | 근거 |
|---|---|---|
| F01 Runtime | PARTIAL | 짧은 응답, EAGER 2회 재로딩, 실제 32,768 할당과 장문 Provider 응답. 장문 문제 자체는 generation length 실패. 메인 서버는 재로딩 오류, max-loaded/keep-alive/seed는 목표 전체 미충족. |
| F02 Native Agent | PASS | 격리된 invoice.json의 잘못된 합계 42를 43으로 수정하고 실제 Python 검사 명령으로 검증. B 4 model / 3 external tool calls, C 6 model / 5 external tool calls. C는 잘못된 인자 후 복구. [native-gate.json](native-gate.json). |
| F03 Context/IDE | PARTIAL | 기존 회귀 결과를 재사용하고 관련 context/UI/tool surface/terminal/sidecar 46개 검사 통과. 실제 데스크톱 IDE 화면은 확인하지 않았으므로 live UI PASS로 표시하지 않음. |
| F04 Parity/isolation | PASS(관측 계약) | 동일 합성 문제, digest/context/High/호출당 16,384/공통 예산, B/C 모두 실제 수행. 문제별 새 프로세스·home·workspace·허용 도구, 개인 기억/Wiki/trajectory 저장 제외. IRIS 시스템 프롬프트·검색·실행 프로토콜은 의도한 비교 변수. |

F02의 모든 호출은 16,384 상한을 사용했다. 이전 1,024 요청 상한이 이 경로에서 다시 적용되지 않음을 wire 기록으로 확인했다. 특정 문제가 1,024보다 적게 생성했다고 상한이 1,024라는 뜻은 아니다. 실제 공식 smoke에서도 C의 네이티브 검색과 업무 도구 변환을 확인했다.

추가 smoke에서 실제 C 호출의 생성 2,037 토큰도 관측했다. 최종 집중 검사 **66 passed**이며 프로세스 강제 종료 후 checkpoint 복구, 자식 트리 시간 제한, 실제 입력 토큰 예산, 도구 grant와 반환 ID, 공식 비채점 범주 분리까지 포함한다. 실제 네이티브 통신 시나리오는 adapter 수정 후 공식 reward 1.0으로 종료됐다(`wave19-smoke-07`). 모델 오답에 맞춘 prompt 수정은 하지 않았다. 이전 잘못된 adapter 결과는 초기 표본에 합치지 않는다.

도구 응답 파싱 HTTP 500이 smoke 두 건과 초기 평가 한 건에서 반복됐다. 초기 평가의 3개 완료 레코드를 보존하고 나머지 197개 track-task 실행을 중단했다. 별도 정상 READY probe는 도구 파서의 복구 증명이 아니므로, 앞서 기록한 제한적 PILOT_READY=PASS 판단을 철회한다. 이전 smoke 재개는 진단 이력으로만 보존하며 안정성 통과 근거로 사용하지 않는다. Provider 장애를 모델 오답 0점으로 바꾸지 않는다. 최종 판정 원본은 [run-stop.json](run-stop.json)이다.

일반 앱의 기존 `isolated_turn()`과 `_handle_turn()`의 도구 없는 합성 평가 경계는 그대로 유지했다. 신규 benchmark worker는 별도의 명시적 문제 도구 허용 목록과 예산을 검증한 뒤 같은 `_run_agent_turn()` 및 설치된 IRIS Core를 호출한다. 기존 런타임 검증을 공유하되 공식 평가의 준비 상태를 임의로 승격하지 않는다.

정식 평가는 검증된 샘플링·seed, 목표 서버 설정, `enforced_adapter`와 `formal_ready`를 모두 요구한다. 현재 프로필로 `--stage full`을 요청하면 실패하도록 한다. 공식 어댑터의 부재 자체로 구현을 막지 않으며, Provider drift나 장애가 관측되면 추론을 중지한다.
