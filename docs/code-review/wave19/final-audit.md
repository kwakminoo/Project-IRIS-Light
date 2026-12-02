# 최종 남은 작업 감사

2026-12-02 KST. 최종 초기 실행 이후 runtime 코드·profile·평가 의존성을 바꾸지 않았다. 66개 집중/관련 core 검사 통과 결과를 재사용했고 문서 변경만으로 전체 테스트를 반복하지 않았다. `git diff --check`, JSON/JSONL 파싱, 로컬 문서 링크, 원본 결과와 보고서 일치, 200개 planned execution의 PASS2/BLOCKED1/NOT_RUN197, smoke 제외와 코드 hash 불변을 별도로 확인했다. [검사 기록](report-consistency-check.json).

| 영역 | 완료 근거 | 남은 작업 |
|---|---|---|
| baseline / runtime | Git·환경·로그·재로딩·긴 입력 관측 | main CUDA 실패, 반복 tool parser500, 목표 daemon 설정, seed 백엔드 검증 |
| native / IDE | 실제 격리 파일 수정·명령 검증, 기존 context/UI 회귀 | 실제 IRIS IDE 화면 확인 |
| durable runner | 실제 crash/resume, 완료 파일 hash/mtime 불변, owned worker timeout | 전원 장애까지 포함한 저장장치 내구성 검증은 하지 않음 |
| official adapters | IFEval/BFCL/τ² 실제 호출·공식 채점 | BFCL web/vector 및 모든 범주, SWE 실제 image/patch/test 경로 미검증 |
| sampling / scoring | 사전 확정100 IDs, B/C 동일 plan, 비채점 BFCL 분리 | 초기197회 및 전체 평가. BFCL50 plan은 scoring47+diagnostic3이므로 50개 scoring 달성이라고 부를 수 없음 |
| metrics | usage·시간·호출·공식 점수·인프라 오류 기록 | JSON 도메인 오류를 포함한 의미적 tool failure 집계 보강 필요. 현재 카운터는 운영 수준 관측이며 공식 reward와 별개 |
| reproducibility | source snapshot, pinned revisions, package lists, model digest, code/data hashes | seed 결정론 미입증; 다른 PC에서 완전 재현은 미검증. Git 제외 원본의 별도 백업 필요 |
| documentation | 14상태·8답변·reference·결과·학습 방향·resume·Wiki 저장 | 평가가 재개되면 새 조건과 결과를 새 보고서로 추가 |

도구 통계의 오류 감지 범위는 공식 점수를 바꾸는 문제는 아니지만 운영 통계 해석에 영향을 준다. 고정한 run을 소급 수정하지 않았다. 다음 adapter 단계에서 원문 반환값 fixture를 이용해 별도 실패 검사를 먼저 만들고 수정한 뒤 새 코드 버전으로 검증해야 한다.

Provider 장애는 미실행을 정당화하는 실제 차단 조건이다. 현재 gate를 낮추거나 다른 백엔드로 몰래 전환하지 않는다. SWE 자원 부족은 별도 차단이며, Provider가 복구돼도 SWE gate는 따로 통과해야 한다. 공식 문제·정답은 학습/Wiki에 복사하지 않았고 QLoRA를 시작하지 않았다.

자동 승인 검토가 진단 서버 재시작/추가 조치를 `blocked by policy`로 거부한 이력은 [복구 보고서](runtime-recovery.md)에 명시했다. 승인 거부를 우회하지 않았으며 사용자 프로세스와 기존 Docker 컨테이너를 종료하지 않았다.
