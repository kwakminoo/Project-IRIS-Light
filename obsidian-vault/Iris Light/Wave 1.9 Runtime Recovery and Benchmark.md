# Wave 1.9 Runtime Recovery and Benchmark

검증일: 2026-12-02 KST. 공식 문제·정답·도구 trajectory는 이 Wiki에 복사하거나 학습 자료에 편입하지 않는다.

## 현재 상태

**초기200개 track-task 기록 확보, NOT_RUN0. IMPLEMENTATION_READY=PASS / PILOT_READY=PASS(복구 프로필) / FORMAL_READY=BLOCKED.** 정식 전체 평가는 실행하지 않았다. [최종 인수인계](../../docs/code-review/wave19/recovery-05/final-handoff.md).

사용자 페이지 파일 변경·재부팅 후 별도 Ollama11436 로컬 수정 빌드에서 파서·메모리를 복구했다. Windows SWE 공식 Linux 채점, native 도구 dispatch, Java/JavaScript 채점 타입, BFCL 단일 응답의 제출 묶음 전달을 수정했다. 원래 설치된 Ollama11434는 변경하지 않았다. 마지막 관련 코어/gate69개 검사가 통과했고 실제 로컬 모델 검증을 수행했다.

## 실측 범위와 해석 제한

IFEval30/BFCL50/τ²15/SWE5를 B/C 각각 기록했다. 원본 상태는 PASS83 / FAIL65 / BLOCKED52다. 공식 scoring194개 중 checker 출력142개, 별도 format 진단6개이며 미채점은0점으로 바꾸지 않았다.

BFCL initial03/04 C 단일 응답 점수17건은 호출 묶음 누락 결함의 영향을 배제할 수 없어 유효성을 보류했다. 원본 점수·분류를 보존하고 감사 사본에 제한을 명시했다. 이 경로가 섞인 평균은 IRIS의 성능 비교 근거로 사용하지 않는다. 과거 문항을 재응답·재채점하지 않았다.

코드가 다른 실행끼리 점수를 합산하지 않았다. 같은 run·공통 채점 문항 기준으로 IFEval initial04의10개는 B/C 모두90%, 수정 후 BFCL initial05의6개는 B66.7%/C50%였다. 작은 부분 표본이라 일반적인 성능 우열을 확정하지 않는다. [공식 reference·실행별 비교](../../docs/code-review/wave19/recovery-05/cohort-comparison.md).

Context 차단은 고정 입력 예약 한도이며 Windows RAM 부족과 다르다. SWE의 최소 작업 지시와 로컬 τ² 사용자/judge 조건도 해석 한계다. 일반적인 허위 완료율과 불필요 도구 호출률은 미검증이다.

## 재개·재현 및 다음 작업

완료 후 no-op resume에서 신규 모델 호출0회, 원본·상태·호출 파일427개 hash 불변을 확인했다. 초기 미실행은 없으며 [재현 가이드](../../docs/code-review/wave19/recovery-05/reproduction-resume.md)의 초기05 명령은 완료 항목을 건너뛴다. 종료 시 소유 벤치마크 프로세스·컨테이너0개, Commit 여유 약16GiB였다.

남은 범위는 sampling/seed 백엔드 검증과 formal gate, BFCL web search/vector 환경, 보류된 측정의 후속 독립 검증, 실제 IDE 화면, 다른 PC 재현이다. 정식 평가 완료를 전제로 하는 Wave2 진입은 보류한다. 독립 설계와 합성 검증 계획은 진행 가능하다.

MK1은 독립 합성 데이터로 native schema와 호출 묶음, 인자 정확성, 오류 복구, 다단계 제약 유지, 예산 내 종료, 실제 수정 후 검증을 개선한다. Provider/어댑터 실패를 모델 학습 문제와 구분한다. 공식 평가 자료는 evaluation-only로 두고 학습 export에서 제외한다. QLoRA는 시작하지 않았다. [학습 방향](../../docs/code-review/wave19/recovery-05/failure-training-direction.md).

## 근거와 이력

- [최종 결과·14개 상태·8개 인수인계 답변](../../docs/code-review/wave19/recovery-05/final-handoff.md)
- [전체200개 감사](../../docs/code-review/wave19/recovery-05/all-runs-audit.json)
- [런타임·메모리·SWE 복구](../../docs/code-review/wave19/recovery-02/README.md)
- [마지막 BFCL 경계 수정과 실제 검사](../../docs/code-review/wave19/recovery-05/README.md)
- [최초 차단 당시 보고서](../../docs/code-review/wave19/final-handoff.md)

전체 공식 출력·모델 응답·도구·patch·Docker 로그와 source snapshot은 Git 제외 디렉터리 `.tmp/iris-benchmark/runs`에 보존한다. 별도 백업이 필요하다. 원격 push/배포와 학습은 수행하지 않았다. 이 결과는 전체 공식 점수나 성능 인증이 아니다.
