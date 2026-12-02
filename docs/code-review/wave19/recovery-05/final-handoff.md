# Wave 1.8 복구 / Wave 1.9 초기 표본 실행 — 최종 인수인계

2026-12-02 KST. **고정 초기 계획200개 track-task의 기록을 모두 확보했다. 초기 NOT_RUN=0. 정식 전체 평가는 NOT_RUN / FORMAL_READY=BLOCKED다.** 12:48 KST에 마지막 항목을 저장했고, 추론 없는 재개와 무결성 검증까지 마쳤다. 이번 후속 복구 작업은08:58 KST에 시작한7시간 운영 상한 안에서 종료했다.

사용자가 페이지 파일을 설정하고 재부팅한 뒤, 별도 Ollama11436에서 파서·메모리 문제를 복구했다. 추가로 Windows SWE grading, native dispatch, Java/JavaScript 채점 타입, BFCL 단일 응답의 호출 묶음 전달을 수정했다. 원래 설치된 Ollama11434는 변경하지 않았다.

**중요한 해석 제한:** initial03/04 BFCL C 단일 응답의 checker 점수17건은 어댑터의 호출 누락 영향을 배제할 수 없다. 원본 score/status를 보존했지만 후속 사본에는 audit_status=BLOCKED, score_validity=UNVERIFIED_ADAPTER_BOUNDARY를 붙였다. 해당 경로가 섞인 평균으로 성능 우열을 주장하지 않는다. [실패 재현·수정·검증](README.md).

## 요구한14개 종료 상태

| 항목 | 상태 | 증거와 남은 범위 |
|---|---|---|
| Ollama Runtime Recovery | PASS | 11436 로컬 수정 프로필에서 reload·장문·도구 왕복과 실제 평가. [복구 기록](../recovery-02/README.md), [종료 환경](environment-after.json). 원본 설치 전체 복구를 뜻하지 않음. |
| Wave 1.8 Final Validation | PARTIAL | 실제 B/C 파일 수정·명령 검증 PASS. 관련 core/gate69개 PASS. 실제 IDE 화면 미검증. [gate](../recovery-04/entry-gate.md). |
| Wave 1.9 Benchmark Core | PASS | 고정 선택·격리·예산·원본 저장·프로필/코드 검증·resume. [코어60개](core-checks.txt), [gate9개](final-gate-core-checks.txt), [재개 무결성](resume-verified.json). |
| IFEval Adapter | PASS | 공식 strict/loose prompt·instruction checker, 실제 B30/C29개 점수. C1개 context 미채점. |
| BFCL V4 Adapter | PARTIAL | 공식 single/multi-turn·언어별 checker와 native 제출 수정. web search/vector 환경 미준비, 과거 C17개 유효성 보류. |
| Tau2-Bench Adapter | PARTIAL | 고정 τ² v0.2.0 환경과 실제 reward. 로컬20B simulator/judge 및 context 제약을 공개 조건과 구분. |
| SWE-Bench Verified Adapter | PARTIAL | 고정 Linux 공식 harness로 실제 grading 완료. 준비한5개 초기 문항 범위, 최소 coding scaffold 한계. |
| 실제 IFEval 결과 | PARTIAL | 초기 B/C 각30개 기록. checker 출력 B30/C29개, 전체541문항 중 부분 평가. |
| 실제 BFCL V4 결과 | PARTIAL | B/C 각50개 기록(각3개 비채점 진단). checker 출력 B32/C30개, 그중 C17개 해석 보류. 전체scoring5106문항 중 부분 평가. |
| 실제 Tau2-Bench 결과 | PARTIAL | B/C 각15개 기록, checker 출력 B11/C3개. 전체278문항 중 부분 평가. |
| 실제 SWE-Bench Verified 결과 | PARTIAL | B/C 각5개 기록, 실제 resolved 점수 B4/C3개 모두0. 전체500문항 중 부분 평가. |
| Track B/C 비교 | PARTIAL | 같은 run·같은 문항·양쪽 채점된 표본만 비교. BFCL 과거 혼합 평균은 해석 보류. [실행별 표](cohort-comparison.md). |
| 재현 가능성 및 Resume | PARTIAL | 200개 중복/누락 없음, 기존182개hash 보존, no-op resume에서427개 파일 불변. seed 결정론·다른 PC 완전 재현 미입증. |
| IRIS MK1 학습 방향 분석 | PASS | Provider/하드웨어·어댑터·IRIS 시스템·모델 행동을 분리하고 평가 오염 방지 정책 기록. [분석](failure-training-direction.md). |

## 1. 무엇을 해결했는가?

사용자 페이지 파일 적용 후 Commit limit 약79GiB를 확인했다. 종료 시 Commit 여유 약16GiB, RAM 여유 약14.5GiB, 디스크 여유 약205GiB였다. 모델 재로딩 후 약1.2GiB까지 줄던 최초 차단 상태에서 회복됐다. 초기 준비 중 WSL의 clean 파일 캐시를 한 차례 회수했으며 벤치마크 실행 도중 반복 정리는 하지 않았다.

Ollama Harmony 파서는 malformed tool JSON을 원문 content로 반환하도록 최소 수정했다. 잘못된 명령을 실행하거나 모델 인자를 고쳐주지 않는다. 복구 서버 로그에서 CUDA MUL_MAT/shared-object/OOM 오류 패턴은 관측되지 않았고, HTTP500은10:04:54의 소유 runner 취소1건뿐이었다. 이 취소는 새 파서 장애로 집계하지 않는다. 이 근거는 이번 관측 범위이며 영구적인 무장애 보장이 아니다.

## 2. 무엇을 구현했는가?

기존 IRIS Core를 사용하는4종 공식 어댑터, 문제별 새 세션/workspace와 명시적 도구 grant, 공통 모델·context·High·생성/호출/시간 제한, 즉시 저장과 resume를 구현·보강했다. SWE의 공식 gold test는 모델 종료 후 격리된 Linux grader에서만 적용한다. native 실행 전에 잘못된 인자를 공식 driver로 넘기던 문제와 AST 채점용 원본 타입 문제를 고쳤다.

마지막 수정은 BFCL C 단일 응답에서 실제 native 제출 묶음을 모아 추가 모델 호출 전에 종료하는 것이다. [공식 합성 정답/오답](official-after.txt), [실제 native worker replay](native-replay.jsonl), [실제 모델의0점도 보존한 검사](live-outcome-review.json)로 소프트웨어와 모델 결과를 구분했다. replay의 합성 토큰은 실측 성능/비용에 포함하지 않는다.

## 3. 어떤 실제 결과가 나왔는가?

초기100문항 × B/C=200개 기록이다. **원본 상태 기준 PASS83 / FAIL65 / BLOCKED52**, NOT_RUN0. 공식 scoring 대상194개 중 checker 점수가 있는 것은142개이며, 이 중17개는 위 어댑터 감사로 유효성이 보류된다. 나머지52개 scoring 대상은 미채점이고, 별도로 BFCL format 진단6개가 있다. 실제 모델 빈 응답처럼 FAIL이어도 공식 점수가 없는 사례가 있으므로 상태 수와 유효 채점 수는 같은 지표가 아니다.

원본 failure_type은 MODEL65, CONTEXT36, ENVIRONMENT12, SYSTEM2, PROVIDER1, BUDGET_EXCEEDED1이다. 이 역사적 분류를 보존했으며, 어댑터 영향을 받는17개를 모델 능력으로 단정하지 않는다. SYSTEM2건은 이전 native 인자 전달 및 Java 채점 오류다. 최신 initial05의18개에서는 Provider/SYSTEM/EVALUATOR 오류가 없었다.

| Benchmark | B 기록 / checker 점수 | C 기록 / checker 점수 | 전체 데이터와 추가 한계 |
|---|---|---|---|
| IFEval | 30 / 30 | 30 / 29 | 541문항; C1개 context 차단 |
| BFCL V4 | 50 / 32 | 50 / 30 | scoring5106문항; 각3개 format 진단 별도, C점수17개 유효성 보류 |
| τ²-bench | 15 / 11 | 15 / 3 | 278문항; 로컬 사용자/judge 조건 |
| SWE Verified | 5 / 4 | 5 / 3 | 500문항; 실제 채점7개 모두 resolved0 |

이 표는 실행 coverage이며 점수 평균을 run 사이에 합친 것이 아니다. 초기01/02/03/04/05의 기록 수는3/26/87/66/18개다. smoke·합성 검사·Provider replay는 모두 초기 성능 집계에서 제외했다. [전체 감사](all-runs-audit.json), [200개 coverage](benchmark-coverage.json), [실행별 공식 reference 비교](cohort-comparison.md).

## 4. 순정 모델 대비 IRIS의 성능은 어떠한가?

다음은 같은 run에서 양쪽 모두 채점된 동일 문항만의 비교다. 서로 다른 run을 합산하지 않으며 context 차단이 많은 C의 선택 편향을 감안해야 한다.

| Benchmark / run | 공통 채점 문항 | B | C | C−B |
|---|---:|---:|---:|---:|
| IFEval strict / initial04 | 10 | 90.0% | 90.0% | 0%p |
| BFCL accuracy / initial05 | 6 | 66.7% | 50.0% | −16.7%p |
| τ² reward / initial03 | 2 | 0% | 0% | 0%p |
| SWE resolved / initial02 | 2 | 0% | 0% | 0%p |

IFEval initial03의 공통14개도 양쪽92.9%였다. 작은 부분 표본이며 IRIS의 일반적 우열이나 공개 leaderboard 차이를 확정하지 않는다. BFCL initial03/04의 혼합 평균은 전달 결함 때문에 성능 비교에 쓰지 않는다. 범주별 성능, 토큰·시간·호출 비용, 반복 호출 관측은 각 run의 summary JSON/CSV와 [실행별 분석 링크](cohort-comparison.md)에 있다.

## 5. 아직 해결되지 않은 문제는 무엇인가?

- seed의 백엔드 적용·결정론, 나머지 sampling 증거와 formal readiness. [full 거부 증거](../recovery-04/formal-gate-check.json). 정식 전체 평가는 실행하지 않았다.
- BFCL web search/vector 환경, 과거 C17개 점수의 유효성, 전 범주 검증. 원본 문항 재응답으로 점수를 교체하지 않았다.
- C의 system/schema/history 비용과 고정 입력 예약 한도. CONTEXT를 Windows RAM 부족과 혼동하지 않는다.
- SWE는 공식 problem_statement 중심의 최소 지시다. 일부 모델은 설명이나 제안으로 끝나 실제 patch가 없었다. resolved0을 순수 모델 코드 능력에만 귀속하지 않는다.
- 실제 IDE 화면, 다른 PC 재현, 일반적인 허위 완료율·불필요 호출률은 미검증. 같은 인자/반환 반복 수는 필요성 판단과 구분한다.

[남은 범위 감사](../recovery-03/remaining-audit.md)와 [이번 어댑터 감사](README.md)에 상세 한계를 기록했다.

## 6. 평가 재개 명령은 무엇인가?

초기 미실행은0개다. 다음 명령은 완료한18개를 모두 건너뛰며, 실제로 신규 모델 호출0회·427개 원본/상태/호출 파일hash 불변을 확인했다. [증거](resume-verified.json).

```powershell
Set-Location 'C:\Users\kwakm\Desktop\Cusor-Project\Project-IRIS-Light-main'
.venv\Scripts\python.exe docs/code-review/wave19/recovery-03/continue-initial.py --recovery recovery-05 --time-budget 7200
```

모델 준비, 원본 백업, 보고서 재생성은 [재현 가이드](reproduction-resume.md)에 있다. full은 gate 해결과 새 실행 계약·운영 창이 필요하다. 같은 run의 manifest를 바꾸거나 이전 FAIL/BLOCKED를 지우지 않는다.

## 7. Wave2로 진입할 수 있는가?

독립적인 설계와 합성 검증 계획은 진행 가능하다. **정식 평가 완료 또는 IRIS 성능 향상을 전제로 한 진입은 BLOCKED**다. 전체 평가가 미실행이고 어댑터 감사로 보류된 점수도 있다. 구현·파일럿·정식 gate를 구분한다.

## 8. MK1 학습에서 무엇을 개선해야 하는가?

독립 합성 자료로 native 프로토콜·schema 준수, 독립 호출 묶음, 인자 정확성, 도구 오류 해석과 제한된 복구, 다단계 제약 유지, 실제 수정 후 검증, 예산 내 종료와 근거 있는 완료 선언을 개선한다. 공식 문제·정답·trajectory·문장 변형은 학습 export에서 제외하며 출처/hash/중복검사와 split을 고정한다. [구체적 방향](failure-training-direction.md). QLoRA 학습은 시작하지 않았다.

## 종료 환경과 보존

최종 코드 `f99df514ef5d9ad24b4340b0bfb21cbef1d6519e528eb1f816e2ff2dee3910d6`. 원본 Git HEAD와 데이터/공식 소스/패키지/model/image pin은 각 run manifest에 있다. `.tmp/iris-benchmark/runs`의 items가 기준이며 source snapshot, official checker 원문, 도구 결과, patch와 Docker 로그를 함께 보존한다. Git 제외 자료는 별도 백업이 필요하다.

종료 시 소유 벤치마크 프로세스·컨테이너는0개다. 복구 서버11436은 모델1개를 유지하며30분 idle 만료 설정이다. 원본 서버·사용자 앱을 종료하지 않았다. 원격 push/배포, 브랜치 강제 변경, 드라이버 변경, 모델 삭제, 클라우드 fallback, QLoRA는 하지 않았다. 실제 UI와 정식 전체 평가는 미검증이며 이 보고서를 전체 공식 점수로 사용하면 안 된다.
