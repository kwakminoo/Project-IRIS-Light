# Wave 1.8 Recovery / Wave 1.9 Benchmark — 최종 인수인계

> **최신 완료 보고서 — 2026-12-02:** 초기200개 기록을 모두 확보했고 NOT_RUN=0이다. 파서·메모리 및 어댑터 복구, 실제 결과, BFCL C17개 유효성 보류, full gate 차단과 재개 검증은 [최종 인수인계](recovery-05/final-handoff.md)를 확인한다. 아래는1차 종료 당시의 이력이다.

2026-12-02 KST. **구현과 실제 진단은 진행했으나, 초기·전체 벤치마크를 완료하지 못했다.** 반복된 Ollama tool-call parser HTTP 500과 Windows Commit 여유 부족이 남았다. 최종 진입 판정은 **IMPLEMENTATION_READY=PASS / PILOT_READY=BLOCKED / FORMAL_READY=BLOCKED**다. 일시적인 READY 성공을 안정성 통과로 간주했던 중간 판단을 정정했다.

기준 HEAD `1ef693859ad9ab3f2c124ea03bc56102953b68fa`, 시작 작업 트리 clean. 작업은 약 02:58 KST에 시작했고 7시간 상한 전에 중단·인수인계를 수행했다. 시간 부족 때문이 아니라 Provider gate 때문이다. 사용자 프로세스 종료, 재부팅, 드라이버·모델 삭제, 원격 push/배포, QLoRA는 하지 않았다.

## 요구한 14개 종료 상태

| 항목 | 상태 | 실제 증거 / 남은 범위 |
|---|---|---|
| Ollama Runtime Recovery | PARTIAL | EAGER 진단 서버에서 2회 reload와 32,768 context 추론 성공. 원 서버 CUDA 및 도구 parser500 문제 미해결. [보고서](runtime-recovery.md) |
| Wave 1.8 Final Validation | PARTIAL | 네이티브 파일 읽기→수정→명령 검증 B/C 성공. F01/F03 일부 미완료, pilot/formal 차단. [게이트](entry-gate.md) |
| Wave 1.9 Benchmark Core | PARTIAL | CLI·격리·예산·영속 저장·resume·공식 점수/오류 분리 검증, 집중/관련 core 66 tests passed. 의미적 도구 오류 통계는 추가 보강 필요. [구현](architecture-implementation.md) |
| IFEval Adapter | PASS | 고정 공식 데이터와 Strict/Loose prompt/instruction checker, 실제 B/C 최종 답변 채점 |
| BFCL V4 Adapter | PARTIAL | 실제 single/multi-turn 공식 채점. memory 일부 경로 실행. web search/vector memory 미준비, 전체 범주 미검증 |
| Tau2-Bench Adapter | PARTIAL | 올바른 v0.2.0 고정, 공식 환경·로컬 simulator·reward 연동. 실제 C telecom reward1, 모든 도메인 B/C 완전 검증 아님 |
| SWE-Bench Verified Adapter | PARTIAL | 고정 500문제·Docker harness 연결 구현. 자원 gate 차단으로 실제 patch grading 미검증 |
| 실제 IFEval 결과 | PARTIAL | 초기 동일 1/541문항 B/C 모두 Strict/Loose 통과. 트랙별 초기 목표 30 미달 |
| 실제 BFCL V4 결과 | PARTIAL | smoke 공식 점수 존재. 초기 공식 scoring 0/5,106, format 진단 B Provider 실패 |
| 실제 Tau2-Bench 결과 | PARTIAL | smoke 실제 reward 존재. 초기 0/278, NOT_RUN |
| 실제 SWE-Bench Verified 결과 | BLOCKED | smoke 자원 gate; 공식 모델 patch/test 결과 0/500, 점수 없음 |
| Track B/C 비교 | PARTIAL | 초기 동일 1문항만 비교 가능. 개선·하락 일반화 불가. [결과 분석](benchmark-analysis.md) |
| 재현 가능성 및 Resume | PARTIAL | ID·revision·코드·환경 동결과 실제 resume 검증 PASS. seed 결정론/Provider 안정성 미입증. [가이드](reproduction-resume.md) |
| IRIS MK1 학습 방향 분석 | PASS | 책임 4종 분리, 일반화한 개선 목표 및 평가 오염 방지 정책 작성. [분석](failure-training-direction.md) |

## 1. 무엇을 해결했는가?

64,000 context 설정 경로를 찾고, 실제 할당 32,768과 요청 생성 상한 16,384를 별도로 검증했다. 일반 앱 경로를 바꾸지 않고 benchmark가 기존 IRIS Core의 네이티브 실행을 사용하도록 연결했다. 실제 C 생성 2,037토큰으로 기존 1,024 제한이 이 경로에 적용되지 않음을 관측했다. 내부 검색 도구를 공식 답안으로 넘기던 오류, 공식 도구 결과 연결 순서, grant 밖 사용자 도구 전달, Tau 평가 세대 선택 및 외부 judge 기본 경로를 수정했다.

CUDA 영구 복구나 Ollama parser 수정까지 성공한 것은 아니다. EAGER의 성공 관측과 실제 장문 요청의 transport 성공을 작업 성공과 구분했다. 장문은 생성 16,384를 소진하고 최종 답이 없어 실패했다.

## 2. 무엇을 구현했는가?

`iris/benchmark`에 네 종류의 공식 데이터·driver·checker를 연결하고, 문제별 새 세션·workspace·명시적 도구 grant·호출/토큰/시간 예산을 추가했다. 원본 결과를 문제 종료 즉시 atomic 저장하고 동일 run의 완료 결과를 건너뛴다. 설치된 IRIS Core를 사용하며 별도 Agent는 만들지 않았다. 공식 평가 의존성은 제품 환경과 분리했다. 샘플링 준비가 안 된 현재 프로필로 full 실행은 거부된다.

## 3. 어떤 실제 벤치마크 결과가 나왔는가?

사전 계획은 IFEval30/BFCL50/τ²15/SWE5 × B/C였다. **200 track-task 중 완료 레코드 3개: 공식 채점 IFEval2개, BFCL Provider 차단1개. 197개 NOT_RUN.** 별도 smoke43개는 버전과 어댑터 변경을 포함한 진단이며 초기 점수에 합치지 않았다. 공식 전체 점수는 없다. BFCL 50개 plan 중 3개는 공식 비채점 format 진단이라 scoring 목표는 47개다.

## 4. 순정 모델 대비 IRIS의 성능은 어떠한가?

초기 IFEval 동일 1문항의 정확도는 B/C 모두 100%(1/1), 차이 0%p다. B는 입력96/생성13,976토큰·94.15초, C는 입력487/생성4,110토큰·31.81초였다. 한 문항이므로 일반적인 성능 우열을 주장할 수 없다. BFCL multi-turn smoke의 B1/C0과 τ² C telecom smoke reward1은 실행 사례로만 해석한다. 서로 다른 코드·문항·환경의 smoke를 합산해 IRIS 개선율을 만들지 않았다.

## 5. 아직 해결되지 않은 문제는 무엇인가?

우선순위대로 남은 작업을 분리했다.

1. **Provider 복구:** 세 번 관측된 도구 parser500과 메인 서버 CUDA reload 실패. 실제 합성 도구 상호작용과 재로딩을 반복 검증해야 한다. READY만으로 gate를 올리지 않는다.
2. **목표 daemon 설정:** max-loaded는 0(auto), 기본 keep-alive는 5m다. preload의 실제 expiry30m와 구분한다. seed의 실제 결정론도 미입증이다.
3. **SWE 환경:** 종료 시 Commit 여유 약1.86GiB로 운영 gate8GiB에 미달. 실제 Docker patch 채점 smoke가 필요하다. 이것은 공식 SWE 최소 사양 주장과 별개의 이 PC 운영 한도다.
4. **어댑터 범위:** BFCL web search/vector memory 미지원, 나머지 전체 범주와 SWE 실제 채점 미검증. Tau 로컬 simulator/judge의 신뢰성도 추가 관측 필요. 도구 카운터는 예외/문자열 오류 중심이며 정상 반환 JSON의 도메인 오류를 모두 실패로 집계하지 못하므로 의미적 도구 성공률로 사용할 수 없다.
5. **평가:** 초기 미실행197회와 full 전부. 실패 항목을 삭제하거나 점수가 낮다는 이유로 재응답하지 않는다.
6. **제품 UI:** 관련 결정론적 회귀는 통과했으나 실제 IRIS IDE 화면의 줄바꿈·context 표시는 확인하지 못했다.

진단 서버11435는 남아 있다. 04:29 KST 관측 당시 동일 모델 한 개, expiry04:52 KST였다. 사용자 메인 서버와 기존 Docker 컨테이너는 종료하지 않았다. 현재 source/package/profile은 초기 실행 이후 변경하지 않았다.

자동 승인 검토가 진단 Ollama 서버를 재시작하거나 새 설정 서버를 추가하는 조치를 `blocked by policy`로 거부했다. 따라서 max-loaded=1 등 목표 daemon 설정 변경을 완료하지 못했고 거부를 우회하지 않았다. 사용자 프로세스를 종료하라는 권고나 종료 명령을 대신 남기지 않는다.

## 6. 평가 재개 명령은 무엇인가?

**현재 즉시 재개 금지: PILOT_READY=BLOCKED.** Provider가 동일 버전·프로필·코드로 실제 복구됐을 때만 아래 명령으로 미완료 항목을 이어간다. 완료한 3개 기록은 재실행하지 않는다.

```powershell
Set-Location 'C:\Users\kwakm\Desktop\Cusor-Project\Project-IRIS-Light-main'
.venv\Scripts\python.exe -m iris.benchmark.runner --run-id wave19-initial-01 --stage initial --profile docs/code-review/wave19/pilot-profile.json --allow-pilot --time-budget 18000 --resume
```

Ollama 업그레이드나 프로필·코드·의존성 변경으로 복구한다면 **새 프로필·새 run ID·새 gate/smoke 검증**을 사용한다. 같은 run의 manifest를 수정하거나 기존 BLOCKED를 덮어쓰지 않는다. 자세한 preload, 소스 pin, 환경 복원, 예산 및 데이터 보관 방법은 [Reproduction & Resume](reproduction-resume.md)에 있다.

## 7. Wave 2로 진입할 수 있는가?

**정식 평가 완료를 전제로 하는 진입은 BLOCKED.** 독립적인 설계·합성 데이터 정책 작업은 가능하다. 현재 결과로 IRIS 성능 향상이나 MK1 학습 효과를 승인할 근거는 부족하다. 먼저 Provider/자원 gate를 해결하고 초기 표본을 확보해야 한다.

## 8. MK1 학습에서 무엇을 개선해야 하는가?

독립 합성 데이터로 정확한 도구 선택·인자 생성, 도구 오류 이해와 복구, 다단계 제약 유지, 예산 안에서 최종 답변 생성, 실행 후 검증과 근거 있는 완료 선언을 다룬다. Provider500·평가 어댑터 버그는 모델 학습 문제와 분리한다. 공식 문제·정답·trajectory는 evaluation-only로 보관하며 Wiki나 학습 export에 넣지 않는다. QLoRA 학습은 시작하지 않았다.

## 증거와 보존 위치

- [환경 manifest](benchmark-environment-manifest.json), [종료 환경](environment-after.json), [run manifest 요약](benchmark-run-manifest.json), [공식 revision](dataset-sources.json), [패키지 lock](evaluator-requirements.lock.txt).
- [JSONL](benchmark-results.jsonl), [JSON](benchmark-results.json), [CSV](benchmark-summary.csv), [미실행 포함 coverage](benchmark-coverage.json), [보고서 일치 검사](report-consistency-check.json).
- [66개 검사 결과](final-core-checks.txt), [실제 native gate](native-gate.json), [실제 resume 불변 검증](smoke-resume-verified.json), [full gate 차단](formal-gate-check.txt), [최종 중단 판정](run-stop.json).
- [최종 남은 작업 감사](final-audit.md): 구현·실행·통계 한계를 분리했다.
- 전체 공식 채점 출력·도구 결과·실행 로그: `.tmp/iris-benchmark/runs/<run-id>/items` 및 `work`. 초기 run에는 `source-changes.zip`, `source-runtime.patch`, 전체 `manifest.json`도 보존했다. 이 디렉터리는 Git에서 제외되므로 따로 백업해야 한다.
- Obsidian: `Iris Light/Wave 1.9 Runtime Recovery and Benchmark`. 문제·정답 없이 상태와 일반화한 방향만 기록했다.

원격 push/배포 및 전체 재시험은 수행하지 않았다. 위험은 미복구 Provider, 낮은 Commit 여유, 극히 작은 초기 표본이며 정식 성능 수치로 사용할 수 없다.
