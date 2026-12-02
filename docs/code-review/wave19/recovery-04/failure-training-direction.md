# 실패 책임과 MK1 개선 방향

초기 표본의 실행별 수치는 [전체 실행 감사](all-runs-audit.json), [현재 실행 분석](benchmark-analysis.md), [이전 실행 분석](../recovery-03/benchmark-analysis.md)에 있다. 코드·프로필이 다른 실행의 성공률을 합산하지 않는다. 아래 관측을 공식 문제·정답·trajectory를 복제하는 학습 자료로 사용하지 않는다.

| 책임 | 실제 관측 | 다음 조치 |
|---|---|---|
| Provider·하드웨어 | 이전 tool parser HTTP500, 모델 재로딩 후 Commit 여유 약1.2GiB | 로컬 Harmony 최소 수정과 사용자 페이지 파일 변경으로 복구. 사용자 원본 Ollama에 자동 이식하지 않았으므로 일반 앱 복구는 별도 검증 대상. |
| 어댑터 | Windows SWE resource import, native 검증 전 malformed 인자 전달, Java/JS 입력용 타입을 공식 checker에 전달 | 고정 Linux grader, 실제 native callback만 연결, 채점용 원본 타입 복원. 이는 모델 학습으로 해결할 문제가 아님. |
| IRIS 시스템·계약 | C의 system/schema/history 비용과 고정 입력 예약으로 CONTEXT 차단 | 차단 빈도를 모델 오답과 분리. 후속 실험에서 context 비용을 먼저 측정하고 작업 계약을 사전 동결. 현재 결과를 본 뒤 예산을 바꾸지 않음. BFCL 요약 메모리 B는 모델40회 한도로 미채점 종료되어 BUDGET_EXCEEDED로 보존. |
| 환경 범위 | BFCL web search/vector memory 미준비 | 로컬 전용 평가 범위와 외부 환경 요구를 명시. 미지원 문제를 쉬운 문제로 바꾸지 않음. |
| 모델 행동 | 잘못된 도구·인자, 제약 위반, 도구 사용 뒤에도 공식 reward/accuracy0 | 독립 합성 시나리오에서 프로토콜·인자·결과 해석·제약 유지·예산 내 종료를 개선. |
| 작업 지시 | SWE 일부 최종 설명은 생성됐지만 실제 patch가 없었음 | 공통 coding scaffold가 공식 problem_statement 중심인 한계를 명시. 후속 독립 실험에서 수정·검증 계약을 사전에 고정. |

MK1의 합성 훈련 목표는 schema에 맞는 도구 선택과 인자 생성, 도구 오류에 근거한 제한된 복구, 여러 단계의 제약 유지, 실제 수정 후 diff·테스트 확인, 근거 없는 완료 선언 방지다. 단순 반복 호출 수와 불필요한 호출 수는 같지 않다. 반환값까지 같은 반복은 분석 신호로 남기지만 불필요 여부의 확정률은 UNVERIFIED다.

SWE official grader는 설명이나 제안 코드를 적용된 patch로 간주하지 않았다. 관측한 채점 표본에서 명백한 허위 완료 선언은 확정하지 못했으며, 일반적인 허위 완료율을0%라고 보고하지 않는다. 실제 변경 없이 종료된 이유에는 모델 행동과 최소 작업 지시가 함께 관여할 수 있다. 자세한 한계는 [감사 기록](../recovery-03/remaining-audit.md)에 있다.

공식 데이터는 evaluation-only 저장소에 두고 합성 학습 디렉터리와 분리한다. 학습 후보에는 출처·생성 규칙·hash를 기록하며 공식 문제·정답·문장 변형·trajectory와 중복 검사를 시행한다. 학습·개발검증·최종평가 split은 사전에 고정한다. 이번 작업에서는 합성 데이터 export나 QLoRA 학습을 시작하지 않았다.

Wave2의 설계 및 독립 합성 검증 계획은 진행할 수 있다. 정식 평가 완료 또는 IRIS의 일반적인 성능 개선을 전제로 한 승인은 현재 증거로 내리지 않는다.
