# 실패 귀속

공식 Phase03 benchmark 실패 집합은 비어 있다. 120건은 NOT_RUN이며 실패점수0으로 변환하지 않는다.

| 증거 | 귀속 | 판단 |
|---|---|---|
| `live-smoke.json`: read_file README.md | MODEL | 허용된 calc.py 대신 다른 경로 요청. host 실패 반환; 모델이 실제 파일 수정하지 않았다고 단독으로 런타임 결함을 뜻하지 않음 |
| 같은 기록: `artifact_read(operation=preview)` | MODEL | 계약은 metadata/read/search. 실제 ID와 저장된 SHA는 정상; 잘못된 옵션을 거부 |
| 같은 기록: memory resource gate | ENVIRONMENT | 현재 Commit8GiB 보호 기준 미달로 다음 추론 차단. CONTEXT overflow와 별개 |
| 같은 기록: patch 빈 문자열, check.py exit1 | MIXED | 모델 오류와 자원 중단의 복합 결과. 모델만의 코딩 실패율로 추정 불가 |
| benchmark C가 product 결과 저장기를 경유하지 않았음 | SYSTEM / 평가조건 | 이번 harness에서 같은 ResultArtifacts/save/query/project_result를 연결. 제품 저장기 재설계 없음 |
| 이전 SWE 설명만 작성한 사례 | MIXED | 최소 작업 지시의 영향과 모델 행동을 구분. 공통 coding 계약을 이번에 고정했으며 과거 점수를 교체하지 않음 |
| 이전 BFCL C17개 | EVALUATOR 영향 가능 | 원본 상태·점수 보존, 유효 비교에서 제외. recovery05 공식 checker 합성 검증 재사용 |

이번 실제 native 작업은 원본 source를1회 실행하고 저장·metadata 조회까지 성공했다. 생성된 artifact_id가 잘못됐다는 초기 해석은 원문 확인 후 철회했다. 내용 검색 및 파일 수정까지 성공한 것으로 확대하지 않는다.

Tau2는 Agent/Simulator/Judge를 별도 LocalSession 및 call ledger로 보존한다. 이번 보완의 `failure_role`은 예외가 발생할 때 마지막으로 활성화된 모델/도구 역할을 기록한다. 공식 orchestration/reward 계산에서 난 예외는 traceback과 함께 봐야 하며 마지막 role만으로 귀속하지 않는다. Context, 예산 초과, 환경, evaluator 오류는 독립 failure_type으로 유지한다. 공식 reward 계산은 변경하지 않았다.

모델 개선 후보는 인자/옵션 준수, 도구 오류 후 제한된 복구, 실제 수정·실행 검증 후 종료다. 공식 문제·정답·trajectory·그 변형과 이번 benchmark raw 자료를 학습 export로 제공하지 않는다. Phase02 `training-contract-delta.md`의 독립 합성 계약만 전달하며 IRIS-Model을 직접 수정하지 않았다.
