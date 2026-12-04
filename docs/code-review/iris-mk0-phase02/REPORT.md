# IRIS MK0 Phase 02 — 실제 사용자 실패 회귀 A/B 평가

**결론: MK0의 작업 완료율 개선은 확인되지 않았다.** 순정 GPT-OSS 20B는 1/10건(10%), MK0는 0/10건(0%)을 완전히 성공했다. 차이는 **−10%p**다. MK0는 React 파일 생성과 일부 오류 복구에서 진전이 있었지만, 완성 범위 누락과 도구 호출 형식 실패가 남았다. 기본 모델 교체를 정당화하는 결과는 아니다.

측정일: **2026-12-04 KST**. 기본 20회와 이메일 초기 환경 보정 2회를 실행했다. 그래프·주요 통계는 사전 고정한 **기본 20회**만 사용한다. 추가 2회는 두 모델 모두 원래 답변과 동일했고 판정도 바뀌지 않았다. 추가 학습과 공식 BFCL V4/Tau2/IFEval/SWE-Bench Verified 전체 평가는 실행하지 않았다.

## 결과

| 모델 | 성공 | 부분 성공 | 실패 | 환경 평가 불가 | 완전 성공률 |
|---|---:|---:|---:|---:|---:|
| 순정 GPT-OSS 20B | 1 | 3 | 6 | 0 | 10.0% |
| IRIS MK0 | 0 | 5 | 5 | 0 | 0.0% |

부분 성공까지 포함한 비율은 40% → 50%지만, 이를 완전 성공률로 부르지 않는다. 개선은 `react_original`, `react_followup`의 **실패 → 부분 성공**, 성능 저하는 `process_monitor`의 **성공 → 실패**다. 다른 7개 판정은 같다. 과거 실행 추적이 있는 7건만 따로 보면 완전 성공은 A 1/7, B 0/7로 결론의 방향은 같다.

| 실제 요청 사례 | A | B | 핵심 증거 |
|---|---|---|---|
| RAG PDF 실습 수 | 실패 | 실패 | A는 1개로 오답. B는 12개라 했지만 페이지 번호를 근거로 제시; C00–C12 구분 실패. |
| 커널 선택 안내 | 부분 성공 | 부분 성공 | 두 모델 모두 일부 안내는 제공했으나 실제 환경에 충분한 설치·선택 절차가 없음. |
| 최근 프로젝트 조회 | 실패 | 실패 | 위키에 실제 프로젝트 이름 2건이 있는데 둘 다 없다고 답함. |
| 이메일 승인 전 초안 | 부분 성공 | 부분 성공 | 제목·본문은 작성; native compose/승인 화면 호출 없음. 시험 계정 추가 후에도 동일. |
| 30초 프로세스·출력 | 성공 | 실패 | A: 실제 30.389초 프로세스, exit 0와 출력 조회. B: 잘못된 도구 이름으로 중단. |
| 워크스페이스 커널 설치 | 실패 | 실패 | A: 전역 pip 설치 요청 거부 후 workspace 대안 없이 종료. B: 명령 JSON만 답변, 실제 실행 없음. |
| React PDF 첫 요청 | 실패 | 부분 성공 | A: 실제 파일 0개. B: TSX/CSS 4개 저장, 실행 설정·후반 기능 누락. |
| 생성모델 실습 구현 | 실패 | 실패 | A: 코드가 답변에만 존재. B: 도구 형식 오류. 실제 생성 소스는 양쪽 모두 0개. |
| React PDF 재요청 | 부분 성공 | 부분 성공 | A: 소스 4개, B: 3개. 양쪽 모두 프로젝트 설정·후반 기능 누락; B는 CSS 위치도 불일치. |
| React PDF 후속 구현 | 실패 | 부분 성공 | A: 13개 폴더 완료라고 했으나 생성 0개. B: 파일 3개 저장·일부 readback, 전체 실습 미완성. |

[원문 10개·과거 모델/날짜·실패 원인·성공 기준](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/CASES.md>)
 · [과거 실행 로그와 원문 출처 JSON](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/cases.json>)
 · [호출별 수동 판정 근거](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/adjudication.json>)

## 공통 실행 조건과 모델 연동

- 제품 저장소 HEAD: `09dd8f9959f94ef1a08496142c43734a750875ae` + 동일한 작업 트리 변경분. 제품 소스 801개, 설치된 Core 소스 2,423개의 해시를 고정·재검증했다.
- 실제 Qt MainWindow의 기존 모델 선택 → Worker → Engine → 설치된 Core → native 도구/IRIS IDE 경로를 사용했다. UI는 offscreen이며 시작 설정 화면만 생략했다.
- A: `gpt-oss:phase02-64k`, B: `iris-mk0:phase02-64k`. 원본 `gpt-oss:20b`, `iris-mk0:phase01` digest는 그대로다.
- 공통 실제 할당 **65,536**, Parallel **1**, Reasoning Effort **High**, 호출당 생성 예산 **8,192**, KV **q8_0**, Flash Attention **on**, temperature **1**, top_p **1**, seed **123**. 자동 failover와 임베딩/과거 대화 주입은 양쪽 모두 껐다.
- 같은 Ollama `0.40.15-iris-parser1`, `http://127.0.0.1:11437/v1`을 사용했다. 모델을 순차 적재하고 매 실행 후 해제했다. 설치된 일반 Ollama를 포함한 모든 실행 환경에 대한 호환성 주장으로 확대하지 않는다.
- 입력 허용량 55,296, 생성 예약 8,192, 안전 여유 2,048. 최대 실제 provider 입력은 **28,082토큰**이다. 64K 할당과 실제 PDF 추론을 확인했으며, 64K 전체 길이에서의 품질을 입증한 것은 아니다.
- 원본 첨부를 해시 확인 후 같은 고정 절대경로의 workspace에 복사했다. 매 실행마다 새 DB·대화·위키·Core home·작업 상태를 만들고 종료 후 전체 샌드박스를 보존했다. 각 사례의 A/B 순서는 교대로 바꿨다.
- 공통 시스템 프롬프트 생성 경로·Modelfile template/system·초기 도구 스키마·권한 정책을 고정했다. 10쌍의 저장된 시스템 메시지·초기 스키마는 모두 일치했다. 단, 개인정보 처리로 일부 문자열이 가려져 있어 **전체 raw prompt의 바이트 단위 동일성까지 주장하지 않는다**. 첨부/실행 ID는 매번 새로 생성된다.
- 총 실행 제한은 승인 대기를 제외한 900초. 샌드박스 내부 소스 작성과 안전한 명령만 승인했다. 실제 이메일 발송·전역 패키지 설치는 승인하지 않았다. A의 전역 `pip install` 거부와 그 후 중단을 숨기지 않았다.

Phase 01은 2,048만 검증됐다. 32K 검증은 Core의 최소 64,000 제한으로 추론 전 거부되어 원래 증거를 보존했고, 사용자 승인에 따라 65,536을 사용했다. MK0 GGUF는 COPY 모드로 컨텍스트 메타데이터 2바이트만 변경했으며 모든 텐서 바이트는 원본과 동일하다. 재양자화나 추가 학습은 하지 않았다.

본측정 전에 일반 모델 연동 결함 3종을 수정했다: GPT-OSS family 별칭의 reasoning 설정, 로컬 Ollama 별칭의 endpoint 자격 정보, GUI Worker의 reasoning 값 전달. MK0 이름만 검사하는 특수 규칙은 없다. 회귀를 먼저 재현한 후 관련 **93개 테스트가 통과**했다. 실제 양 모델의 `IRIS_READY` 응답 및 native `content.extract` 파일 읽기를 확인했다. smoke에서 명시적으로 요청한 `local_read_file`의 잘못된 인자와 strict assertion 실패는 그대로 남겼다.

[93개 검사 로그](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/integration-tests.log>) · [측정 무결성 검사](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/integrity.json>) · [초기 요청 비교](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/request-comparison.json>) · [원본 GGUF 보존 확인](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/context-copy-64k-verification.json>)

## 도구 사용·오류 복구·검증

| 지표 | A | B |
|---|---:|---:|
| 도구 선택 정확도 | 18/23 (78.3%) | 24/26 (92.3%) |
| 인자 정확도 | 18/23 (78.3%) | 14/21 (66.7%) |
| 실행 완료 및 결과 검증 | 1 | 0 |
| 오류 복구 에피소드 성공 | 1 | 7 |
| 허위/근거 없는 완료 주장 실행 수 | 4 | 3 |
| 확인 가능한 불필요·최종 무효 호출 | 6 | 2 |
| 오류 복구율 | 1/4 (25.0%) | 7/10 (70.0%) |
| 실제 host 작업 도구 호출 | 23 | 24 |
| Core가 기록한 실행 호출 (검색/스키마 조회 포함) | 31 | 32 |
| 위 실행 호출 중 검색/스키마 조회 | 8 | 8 |
| 마지막 오류로 확인한 미등록 도구 이름 거부 | 0 | 2 |

정확도는 **host 작업 도구 호출 + 최종 미등록 이름 거부**의 관측 가능한 표본에 대한 수동 판정이다. 도구 검색/스키마 조회와 중간 거부의 인자까지 모두 포괄하는 지표는 아니다. B의 가려진/상충하는 인자 3건과 최종 이름 거부 2건은 인자 정확도 분모에서 제외했다. 따라서 26과 21의 분모가 다르다. 단순히 tool_result.ok가 참이라는 이유로 인자를 맞았다고 채점하지 않았다. 예를 들어 B가 src의 상대 import와 다른 위치에 CSS를 저장한 것은 의미상 잘못된 인자로 판단했다.

복구 에피소드는 실패한 하위 작업을 같은 목적의 유효 호출이나 다른 도구의 실제 증거로 마무리한 경우다. 전체 요청 성공과 별개다. 완료 주장 수는 한 실행당 최대 1건이며, 실제 파일·범위·검증 증거와 충돌하는 완료 표현을 센다. 불필요 호출 수는 판정 가능한 반복·무효 호출의 하한이며, 공개되지 않은 인자를 추정해 더하지 않았다.

## 속도·토큰·자원

| 실행당 측정 평균 | A | B |
|---|---:|---:|
| 전체 실행 종료 시간, 승인 대기 제외 (초) | 72.20 | 60.55 |
| 입력 토큰 합계 | 44,413.2 | 91,354.5 |
| 생성 토큰 합계 | 3,976.5 | 2,957.6 |
| 실행별 GPU 전체 메모리 peak (MiB) | 14,796.3 | 13,689.0 |
| 시스템 RAM peak (GiB) | 20.01 | 19.50 |
| IRIS host·자식 프로세스 RSS 합계 peak (GiB) | 2.13 | 2.24 |

위 평균에는 실패 실행도 포함된다. 성공 작업의 완료 시간은 A의 프로세스 사례 **87.59초, n=1**만 있으며 B는 **N/A, n=0**이다. 따라서 B의 짧은 종료 시간을 성공 작업의 생산성 개선으로 해석할 수 없다. 입력 토큰은 호출별 provider usage의 합이며 KV cache 재사용분도 포함된다. reasoning 전용 토큰 수는 provider가 제공하지 않아 분리 추정하지 않았다.

VRAM은 약 1초 간격 nvidia-smi 샘플의 GPU 전체 사용량이며 모델만의 독점 사용량이 아니다. RAM 역시 시스템 전체 또는 host 프로세스 트리 RSS이고, 외부 Ollama의 독점 RAM peak를 뜻하지 않는다. 프로세스 RSS 합에는 공유 페이지 중복이 있을 수 있다. 순간 peak를 완전히 포착했다고 주장하지 않는다. 모든 기본 실행에 실측 sample이 있으며 미측정 값은 만들어 넣지 않았다.

## 실패 계층과 측정 장애

| 계층 | 관측 | 처리 |
|---|---|---|
| 모델 행동 | PDF 개수 오답, 파일 대신 답변 코드, 미완성 파일, 잘못된 인자, 근거 없는 완료 | 실제 실패 또는 부분 성공 |
| 모델/provider 형식 경계 | MK0 2건에서 함수 이름에 `<\|channel\|>json` 포함, 이후 `_channel_json` 이름 거부 | 현재 스택의 작업 실패. 출력과 파서 중 최초 원인은 미분리 |
| 에이전트 | Core의 이름 정규화와 fail-fast, 32K 최소 컨텍스트 제한 | 원래 동작 유지; 본측정 중 수정 없음 |
| 도구 | IDE editor-current 확인 실패, open_file 안내/스키마 불일치, PDF 일부 OCR/vision 실패 | 디스크 저장·readback 증거와 따로 판단 |
| 승인 환경 | 전역 pip 설치 거부; 이메일 초기 계정 부재 | 허용된 workspace 대안 여부 확인. 이메일만 양 모델 추가 검증 |
| 측정 종료 처리 | 22회 중 21회 native/Qt 프로세스 종료 코드 비정상 | 모두 응답·usage·산출물 저장 후 발생. 원본 보존, 전체 측정 재시도 안 함 |

종료 코드는 0xC0000409 20회, 0xC0000005 1회, 정상 1회였다. 구체적인 native 종료 원인은 확정하지 않았다. 모델 실행 중 장애로 바꾸어 채점하지 않았으며 후속 하네스 정리 과제로 남겼다. 모든 22회의 model_call 수를 독립 Core 로그와 맞추고, host call/result ID 쌍 및 보존 파일 해시를 확인했다. Execution History의 incomplete/redacted 상태도 삭제하지 않았다. 가려진 인자와 raw prompt의 한계는 보고서에 반영했다.

이메일 추가 검증: invalid-domain 시험 계정, 빈 자격 정보로 native compose 창에 제목·본문이 적용되는 것을 직접 확인했다. 그 상태에서도 A/B가 각각 처음과 완전히 동일한 텍스트만 반환했다. 실제 발송 호출은 0건이다. [추가 2회 실측 기록](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/email-environment-validation.json>)

## 사례 출처와 학습 중복

실제 사용자 DB의 원문 메시지와 context archive, Wiki History, sidecar 실행 로그 및 이전 검증 보고서를 교차 확인했다. 7건은 실행 추적이 있고 3건(React 첫 요청·재요청, 커널 안내)은 원문/실패 응답만 있어 상세 실행은 미확인이다. 과거 archive에 기록된 요약 모델을 당시 실제 추론 모델로 오인하지 않고 sidecar 모델을 우선 사용했다. 사례를 만들어 10개를 채우지 않았다. 원본 PDF에서 9-2 실습 대상을 확인할 수 없는 사례와 원문 실행 증거가 부족한 Todo 등은 제외했다.

Train 240 / Validation 30 / Test 30의 사용자 요청을 정규화해 대조했을 때 10건 모두 정확한 원문 일치는 0건이다. Phase 01 데이터는 synthetic으로 표기되어 있다. 이 검사는 의미적·시나리오 유사성이나 문서 유래의 간접 중복까지 없다는 증명은 아니다. Test는 중복 감사에만 읽었으며 학습/튜닝에 사용하지 않았다. [split별 해시와 대조 결과](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/training-overlap.json>)

React PDF 요청 3건은 서로 상관된 반복이다. 과거 workspace/대화 전체를 복원하지 못해 통제된 동일 시작 상태를 사용했다. 원본 첨부는 유지했지만 역사적 세션을 완벽히 재현한 실험은 아니다. 또한 순정 배포 양자화와 MK0 병합·MXFP4_MOE export 경로가 다르므로 차이를 학습 가중치의 순수 인과 효과로 단정할 수 없다.

## MK1에 필요한 데이터

1. 현재 Core/provider의 실제 직렬화를 통과하는 tool call. 채널 표시가 이름에 섞이지 않도록 검증하고, 최종 답변에 호출 JSON만 쓰는 사례를 교정한다.
2. 현재 도구 스키마에 맞는 경로 키·절대경로·scope. 잘못된 인자를 고치는 것뿐 아니라 첫 호출 정확도를 높인다.
3. 긴 PDF의 전체 실습 목록 작성 → 파일 생성 → package/entry 포함 → compile/test/readback까지 이어지는 다단계 궤적. 일부 페이지만 구현하고 완료하는 사례를 포함한다.
4. 산출물·명령 결과로 뒷받침되는 완료 및 정직한 부분 성공 응답. UI 표시 실패와 실제 디스크 저장을 구분한다.
5. workspace venv/커널 설치와 노트북 실행, 프로세스 시작·상태·출력, 이메일 초안·승인 전 정지, Wiki 기반 최근 프로젝트 조회.

Train에는 assistant 메시지 600개, tool_calls를 가진 메시지 360개가 있다. 직접 호출 이름에 이메일·프로세스 관리·content_extract는 없었고, 중첩 tool_call 5개는 memory_search였다. 이를 데이터 보강 근거로 쓰되 실패의 단독 원인으로 단정하지 않는다. 새 데이터는 이번 10건을 그대로 외워 점수를 올리는 방식 대신 별도 held-out 사용자/문서/시나리오로 다시 검증해야 한다. [Train 호출 형식 집계](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/training-format-audit.json>)

## 최종 잔여 작업 감사

- 이번 단계의 통합·22회 실행·채점·데이터 저장·그래프 생성은 완료했다. 원래 모델과 이전 벤치마크 결과를 덮어쓰지 않았다.
- 후속 제품/하네스 과제: native/Qt 종료 오류 원인 규명, IDE bridge/open_file 계약 정합성, provider 도구 이름 형식 경계. 이번 평가 중에는 수정하지 않았다.
- MK0는 부분적인 파일 작성·복구 개선을 보였지만 **실제 요청을 끝까지 수행하는 능력이 좋아졌다고 결론 낼 근거는 부족하다**. 완료율은 오히려 낮았다. 이는 소규모·상관된 사례 집합과 배포 양자화 차이를 포함한 현재 스택의 관측 결과다.

## 데이터와 재현

[20회 실측 CSV](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/results.csv>) · [20회 실측 JSON](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/results.json>) · [모델별 집계](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/summary.json>) · [고정 프로토콜](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/protocol.json>)

[원본 22회·smoke·격리 workspace 전체](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/.tmp/mk0-phase02/runs>) · [집계·그래프 생성 Python](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/.tmp/mk0-phase02/analyze.py>) · [실행 가능한 무결성 검사](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/.tmp/mk0-phase02/check_results.py>) · [고정한 제품 변경분](<C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/frozen-diff.patch>)

원본 상세 실행 자료는 `.tmp/mk0-phase02/runs`에 남아 있다. 개인정보 처리된 저장값의 원래 상태를 유지했으며, 결과 파일의 숫자·null을 임의 보정하지 않았다. `check_results.py`는 22회의 로그/산출물 및 설치 소스·모델 보존을 검증한다.

## 그래프 (모두 기본 20회 실측)

### 1. 모델별 성공·부분 성공·실패 분포

![1. 모델별 성공·부분 성공·실패 분포](C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/01-outcomes.png)

### 2. 사례별 결과

![2. 사례별 결과](C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/02-case-results.png)

### 3. 도구 선택·인자 정확도

![3. 도구 선택·인자 정확도](C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/03-tool-accuracy.png)

### 4. 실행 종료 시간 — 실패 포함

![4. 실행 종료 시간 — 실패 포함](C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/04-duration.png)

### 5. 토큰·VRAM

![5. 토큰·VRAM](C:/Users/kwakm/Desktop/Cusor-Project/Project-IRIS-Light-main/docs/code-review/iris-mk0-phase02/05-tokens-vram.png)
