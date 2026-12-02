# Wave 1.9 Architecture & Implementation

> 2026-12-02 후속 수정: [공식 Linux SWE grader 및 런타임 복구](recovery-02/README.md), [실제 native dispatch 경계](recovery-03/README.md), [BFCL Java/JavaScript 채점 경계](recovery-04/README.md), [BFCL 단일 응답 제출 묶음](recovery-05/README.md)을 적용했다. 아래는 최초 구현 기록이며 후속 변경은 해당 보고서와 source snapshot에 있다.

공식 평가 패키지는 `.tmp/iris-benchmark/venv`의 별도 Python 3.12 환경에 설치했다. 제품 requirements에는 평가 의존성을 추가하지 않았다. 기존 IRIS Core를 사용하며 새로운 Agent를 만들지 않았다.

| 파일 | 책임 |
|---|---|
| `iris/benchmark/core.py` | 원자적 문제별 저장, 프로세스 lock, 불변 manifest, 예산, 재현 가능한 층화 표본, 오류 분류 |
| `runner.py` | CLI, 4종 교차 실행, 사전 표본 확정, 환경/코드 동결, GPU·disk 검사, 중단/재개, JSONL/CSV |
| `providers.py` | loopback Ollama, digest/context/version 검사, B 직접 루프, C 프로세스/프록시, 공통 wire 샘플링과 호출·토큰·시간 예산 |
| `agent_worker.py` | 개인 home/기억/설정과 분리한 기존 sidecar/Core의 네이티브 실행 |
| `native_driver.py` | IRIS 내부 검색과 공식 업무 도구를 구분하고 공식 도구 결과를 대기 중인 네이티브 턴에 반환 |
| `official.py`, `datasets.py` | 공식 revision 데이터 준비, private evaluator 필드 분리, IFEval 공식 채점, 집계 |
| `bfcl_adapter.py` | 공식 BFCL driver, tool schema, AST/relevance/multi-turn/agentic checker, 가상 실행 환경 |
| `tau2_adapter.py` | 공식 사용자 시뮬레이터·도메인 orchestrator·reward, agent/simulator/judge 별도 로컬 세션 |
| `swe_adapter.py` | 자원 gate, 네트워크 없는 작업 container, patch 추출, 공식 Docker harness |

## 경계와 동등성

B는 공식 최소 대화·도구 드라이버만 사용한다. C는 동일 공식 기능을 IRIS의 도구 검색/설명/호출 프로토콜을 통해 사용한다. 같은 prompt를 강제하는 비교가 아니라 기능·예산·모델을 맞춘 실행 프로토콜 비교다. 단일 Ollama 슬롯이며 에이전트·사용자·판정 모델 호출도 순차적이다.

문제별 독립 workspace와 fresh worker를 사용한다. `skip_memory`, `skip_context_files`, `load_soul_identity=False`, `save_trajectories=False`, `session_db=None`를 적용한다. evaluator의 정답·test patch는 model payload에 넣지 않는다. BFCL memory 문제의 공식 prerequisite 기억은 해당 문제 workspace 안에서만 생성하며 개인 기억과 구분한다. reasoning 원문은 결과 ledger에서 제거한다.

외부 모델 fallback을 막기 위해 Tau2/BFCL worker의 외부 socket 접속을 거부한다. BFCL 가상 실행기가 Python `eval`을 사용하는 점을 확인해, 모델 호출 문자열을 허용된 함수 + literal 인자로 제한한다. SWE 모델 작업 container는 네트워크와 사용자 폴더 mount가 없다. Docker image pull과 공식 evaluator는 모델 작업 종료 후/밖에서 실행한다.

## 저장·예산·통계

`runs/<run-id>/manifest.json`은 데이터 hash, 공식 revision, 코드 hash, 설치된 Core hash, 패키지 버전, 프로필, 모든 단계의 문제 ID를 고정한다. `items/<hash>.json`을 flush/fsync 후 rename한 시점이 문제 완료다. JSONL/CSV는 이 원본에서 재생성한다. lock은 프로세스 종료 시 운영체제가 해제한다. 중단된 문제의 소요 시간도 보수적으로 운영 예산에 포함한다.

설치 Core와 evaluator 양쪽의 package version, 공식 source tree hash도 동결한다. 초기 실행의 현재 코드 snapshot 및 tracked runtime patch를 run 폴더에 보관했다. 미완료 문제를 재개할 때는 새 attempt workspace를 만들고 `retried=true`를 남기며, 완료 결과를 덮어쓰지 않는다. 실제 프로세스 종료/재개 검사와 smoke 완료 6개 파일의 hash·mtime 불변을 확인했다.

호출당 생성 16,384, 입력 안전 여유 1,024, context 32,768, 압축 off. 문자 기반 사전 입력 추정은 보수적 근사이며 실제 입력/생성 토큰은 응답 usage를 기록한다. 알려지지 않은 사용량은 중단한다. 각 benchmark의 세부 예산은 run manifest가 기준이다. IRIS 내부 discovery 호출도 별도 기록하고 도구 예산에 포함한다. 내부 도구 결과 성공 여부를 관측하지 못한 경우 성공으로 꾸미지 않는다.

공식 점수와 인프라 오류를 분리한다. NOT_RUN/BLOCKED를 0점으로 만들지 않는다. IFEval instruction accuracy는 task ratio 평균이 아닌 전체 instruction 분모로 집계한다. BFCL 부분 표본 accuracy를 공식 leaderboard의 범주별 종합점수라고 부르지 않는다. format_sensitivity는 공식 non-scoring 진단 범주다.

format_sensitivity는 BFCL accuracy 분모에서 제외해 별도 diagnostic 수량으로 표시한다. CONTEXT/TIMEOUT/BUDGET_EXCEEDED는 infrastructure와 별도의 execution-limit 통계다. Agent의 호출·토큰과 Simulator/Judge를 더한 total 호출·토큰을 함께 기록한다. 각 역할의 호출·생성 예산은 같은 profile로 따로 강제하며, 시간 deadline은 같은 시나리오 시작부터 계산한다. 200 응답이 비어 있어 공식 메시지 형식을 만들 수 없는 경우 MODEL/미채점으로 기록한다. 실제 usage가 입력 예약을 넘은 결과도 채점하지 않는다.

## 명시적 한계

현재 서버의 FORMAL_READY는 충족되지 않았다. BFCL web_search는 외부 서비스 금지, memory_vector는 공식 encoder 미준비로 BLOCKED다. SWE는 Windows Commit 여유 부족으로 모델 작업 및 공식 Docker 채점을 실행하지 못했다. Tau2의 agent·user simulator·judge가 모두 같은 로컬 20B이므로 공개 점수의 simulator/judge 조건과 다르다. 소규모 단일 시행으로 통계적 유의성을 주장하지 않는다.

최종 PILOT_READY도 반복된 Provider 파싱 오류로 BLOCKED다. `--allow-pilot`은 formal sampling 검사를 생략하는 명시적 진단 옵션이며 Provider 고장에 대한 복구 기능은 아니다. 현재 중단 상태에서 이를 사용해 계속 실행하면 안 된다. 50개 BFCL 초기 plan에는 비채점 format 진단도 포함되어 있으므로 50개 전부를 공식 scoring 문제라고 부를 수 없다. 이미 확정한 plan은 결과를 보고 교체하지 않았다.
