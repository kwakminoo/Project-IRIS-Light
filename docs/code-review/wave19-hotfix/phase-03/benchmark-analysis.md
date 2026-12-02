# Essential baseline 분석

2026-12-02 KST. `wave19-hotfix03-essential-01`은 **준비 완료, 공식 추론 미시작**이다. 실제 CPU 검사와 별도 GPU 합성 검증은 수행했지만 공식 기준 점수는 없다. 판정은 **GPU_VALIDATION_PENDING**이다.

## 표 1. 추론 환경

| 항목 | 현재 관측 / 고정 조건 | 해석 |
|---|---|---|
| 모델 | GPT-OSS 20B, MXFP4 | 원래 digest `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe` |
| Ollama | `0.40.15-iris-parser1`, 전용 11437 | binary SHA는 profile, 실제 프로세스는 environment 증거 |
| 실제 Context | 131072 | `/api/show` 최대와 `/api/ps` 할당을 각각 확인 |
| 실제 KV Cache | q8_0 K/V | Phase 01·02 채택값. 이번 Q4 재탐색 없음 |
| Flash / Parallel / loaded | on / 1 / 1 | 현재 runner와 daemon 환경 검사 |
| CPU/GPU 오프로딩 | total 14393330889 / VRAM 12792511854 bytes | 차이 1600819035 bytes, 약 11.1% 메모리 배치. CPU 연산 비율 아님 |
| VRAM | `/api/ps` 모델 할당 약 11.91GiB | 전체 GPU 메모리 스냅샷과 다른 지표. peak=null |
| Core/Ollama 동기화 | 131072 / 131072 | Phase 02 증거 + 동일 구현 + 이번 native frozen-context 검사 |
| 생성/입력 예약 | 16384 / 110592 tokens | safety reserve 4096, High |
| sampling | temperature 1, top_p 1, seed 123 | seed 전달은 설정, backend 결정론은 UNVERIFIED |
| cloud / 압축 | OFF / OFF | 고정 벤치마크 계약. C는 원본 history 및 결과 archive 사용 |

128K/Q8의 실제 할당과 제한된 실행은 확인됐다. 모든 업무에서 안정적이라는 결론이나 baseline 확정은 아니다.

## 표 2. 벤치마크 성능

| Benchmark | Raw GPT-OSS 20B | IRIS GPT-OSS 20B | 공통 채점 문항 | 점수 차이 | 채점 완료율 |
|---|---|---|---:|---|---|
| IFEval | null, NOT_RUN 10 | null, NOT_RUN 10 | 0 | null | 0/20 |
| BFCL V4 | null, NOT_RUN 30 | null, NOT_RUN 30 | 0 | null | 0/60 |
| Tau2-Bench | null, NOT_RUN 15 | null, NOT_RUN 15 | 0 | null | 0/30 |
| SWE Verified | null, NOT_RUN 5 | null, NOT_RUN 5 | 0 | null | 0/10 |

총 계획120, 실제 공식 시도0, 유효 채점0, PASS0, FAIL0, BLOCKED 항목0, NOT_RUN120이다. 전체 실행을 막은 사전 자원 gate는 개별 문항 BLOCKED120으로 부풀리지 않는다. 전체 계획 대비 검증된 성공은 0/120이지만 이는 모델 정확도 0%라는 의미가 아니다. 유효 채점 집합의 점수는 null이다. IFEval Prompt Strict/Loose 및 Instruction Strict/Loose 모두 미측정이다.

문항 선택은 실행 전에 고정했다. IFEval linked5/new5, BFCL linked14/new16, Tau2 linked6/new9, SWE linked5/new0: 총 linked30/new30. 이전 점수를 선택에 사용하지 않았다. BFCL은 단일, 복수 독립, 다단계, 인자 정확성, 불필요한 도구 요청을 각6개 포함한다. SWE는 기존 초기5개 공식 Linux image를 재사용하므로 독립 표본이 없다. web search/vector 미준비 범주와 format 진단은 이번 점수 표본에서 제외했다. 기존 `memory_kv`와 `memory_rec_sum`도 이 30개 필수 표본 범위에는 포함하지 않았다.

4시간 누적 실행 상한을 동결했다. 기존200개 item wall time 합계8655.68초를 참고하되 새 컨텍스트·작업 계약으로 비용이 달라질 수 있어 여유를 둔 운영 상한이다. 각 문항은 IFEval300/BFCL600/Tau2900/SWE1800초이며 SWE는 grading600초를 예약한다. 상한이 완료 보장은 아니다. 실제 실행 순서는 IFEval → BFCL → Tau2 → SWE, 문항별 B/C 순서를 교대하며 GPU 추론은 직렬이다.

## 표 3. 기존 32K와 현재 비교

| 지표 | 기존 Wave1.9 200건 | 이번 Essential 120건 | 비교 한계 |
|---|---|---|---|
| 컨텍스트 차단 | 36/200 (18%) | NOT_MEASURED | 미실행을 차단 감소로 계산하지 않음 |
| 채점 완료율 | 유효125/공식대상194 (64.43%); 전체계획125/200 (62.5%) | 0/120 | 원래 checker142 중 C17 보류; 별도 진단6 제외 |
| 실제 업무 성공 | 유효 채점 성공76/200, SWE 공식 resolved 7개 모두0 | NOT_MEASURED | 다양한 benchmark 성공을 실제 업무 전체 성공률로 일반화하지 않음 |
| 입력 토큰 | 관측186건 합계3314311 | null | 관측 누락14건을 0으로 추정하지 않음 |
| 생성 토큰 | 관측186건 합계837562 | null | 공식 baseline에 smoke 토큰을 합산하지 않음 |
| 모델/도구 호출 | 859 / 516 | 공식 실행0 / 0 | 합성 검증 별도 |
| item 총 시간 | 8655.68초 / 200건 | 공식 실행0초 | 대기/준비 시간과 구분 |
| SYSTEM / PROVIDER | 2 / 1 | 미측정 | 과거 분류 그대로 보존 |
| 조건 | 32K/F16, initial01~05의 서로 다른 코드와 프로필 | 128K/Q8, Phase02 개선, Artifact bridge, SWE 작업 계약 추가 | 컨텍스트만의 인과 효과를 추정할 수 없음 |

과거 raw PASS83/FAIL65/BLOCKED52는 보존했다. 공식 유효 성공76은 진단과 유효성 보류 사례를 제외한 별도 집계다. 과거 run별 점수는 합산하지 않았다. `historical-comparison.json`의 토큰/시간 합계는 운영량이며 단일 조건 성능 점수가 아니다. OpenAI 공개 점수와 동일 조건으로 비교하지 않는다.

## 표 4. 실패 원인과 후속 방향

| 유형 | 이번 발생 횟수 | 확인된 원인 | 시스템 수정 | 모델 학습 |
|---|---:|---|---|---|
| ENVIRONMENT | 합성 workflow1, 공식 사전 gate 거부 | Windows Commit 여유 부족 | 메모리 설정 임의 변경 없음; 자원 회복 후 재개 | 해당 없음 |
| MODEL | 합성 중 잘못된 파일 경로1 / unsupported preview1 | 실제 실행 인자·옵션 오류 | 오류 응답 정상, 숨겨서 교정하지 않음 | 독립 합성 tool-contract 예시 후보 |
| MIXED | 종합 smoke 미완료1 | 모델 오류 이후 자원 중단; patch 없음 | 공통 런타임 결함 증거 없음 | 전체 실패를 학습 대상으로 단정하지 않음 |
| 평가 harness 누락 | 검토에서2개 경로 보완 | C Artifact 연결 부재, SWE 공통 실제작업 지시 부족 | 이번 최소 수정 및 회귀 통과 | 해당 없음 |
| BFCL 과거 유효성 | C17개 기존 | 과거 제출 경계 영향 배제 불가 | 기존 복구 검증 재사용 | 모델 실패로 쓰지 않음 |

공식 새 문항 실패는0개가 아니라 미측정이다. 합성 workflow와 그 하위 오류를 독립 문항 수로 더하지 않는다.

## 표 5. Wave 2 진입 판정

| 구분 | 상태 / 근거 |
|---|---|
| 완료 | 선행 증거/해시 감사, 현재128K/Q8 관측, 최소 평가기 보완, 집중 CPU 검사, 고정60문항·120건/예산/계약, 기존 기록 보존 |
| 미완료 | 공식120건, 새 평가 경로의 실제 content search→edit→test 종합 성공, 새 Tau2/SWE 실제 채점 |
| 차단 사유 | Commit reserve. 학습 프로세스는 발견되지 않았으며 학습을 종료하지 않음 |
| 후속 개발 | 모델 tool-option 오류는 독립 합성 데이터 후보. 시스템 결함 확인 없는 프롬프트 튜닝 금지 |
| 최종 판정 | **GPU_VALIDATION_PENDING** — 독립 학습·설계는 가능하나 학습 전 baseline 확정 및 WAVE2_READY 주장 불가 |

재개는 `reproduction-resume.md`. 정식 전체 평가 미실행 자체는 차단 이유가 아니다. 이번에 고정한 부분 기준 평가가 아직 실행되지 않았다는 점이 제한이다.
