# Wave 1.9 Final Integration — Phase 01 검증 보고서

2026-12-03 KST. **실제 할당과 IDE 검증은 완료했지만, 수정 후의 일반 대화 및 도구 후속 추론은 미검증이다. PHASE02_READY=false.**

## 최종 판정

| 상태 | 판정 | 범위 |
|---|---|---|
| RUNTIME_PROFILE_READY | true | 선언/선택/전달/보호 CPU 계약 통과, 실제 동일 모델·Provider·128K 로딩 관측 |
| CONTEXT_SYNC_READY | true (CPU) | 실제 할당 기준 예산, fallback 갱신, endpoint 전환, 요청/Usage 분리 구현. GPU 종단 검증은 아래 보류 항목 참조 |
| PRODUCT_INTEGRATION_READY | false | 최종 소스로 대화 1회와 실제 도구+후속 추론 1회 성공 근거가 아직 없음 |
| IDE_INTEGRATION_READY | true | 설치 bundle 일치, 누락 TS 복원, 설치본 파일 생성/연속 열기/수정 실검사 통과 |
| GPU_VALIDATION_PENDING | true | 로딩 관측은 완료. 최종 대화 재검사는 자원 보호에 차단됨 |
| PHASE02_READY | false | 위 실제 제품 acceptance가 남음. CPU 계약은 Phase 02에서 재사용 가능 |

## CPU 및 계약 검사

각 구현 단계는 실패 검사 후 수정했다. 전체 저장소 pytest 실행과 전체 benchmark는 하지 않았다. `run_core_smoke.ps1 -Group fast`는 79개 지정 Core 검사만 실행했다.

| 검사 | 결과 / 증거 |
|---|---|
| 프로필 선택, 기본/사용자 endpoint, 보호 임계값, 실제 할당 상태 | 회귀 파일에 포함. 첫 단계는 모듈 부재로 실패한 뒤 통과 |
| GUI stale fallback, 모델·Provider 전환, high 기본값 전달, Tooltip 분리 | 실패 재현 후 통과 |
| 기존 hotfix/Sidecar/Context/Failover 관련 집중 검사 | 초기 107개 중 2개 실패를 수정. 수정 대상 23 PASS (`stage02-fixed.xml`), 나머지 105 PASS 근거는 `stage02-focused.xml` |
| 이후 집중 회귀 묶음 | 103 PASS (`final-focused.xml`) |
| IDE 설치 필터/누락 복원/기존 파일 보존 | 2 FAIL 재현 후 3 PASS (`stage03-red.xml`, `stage03-green.xml`) |
| Sidecar Qt-free 경계 | 실제 런타임 오류를 CPU subprocess로 재현해 수정. 관련 24 PASS (`sidecar-qt-fixed.xml`) |
| History endpoint / 예약 / backlog | 32 PASS (`history-routing-fixed.xml`) |
| 최종 프로필/할당/History/IDE/요청 모델 묶음 | 58 PASS (`final-audit-contracts.xml`) |
| 최종 오류 상태 전달 | 2 PASS (`final-error-state.xml`). 메모리 차단 및 일반 예외 모두 로딩 상태를 종료함 |
| 최종 Core | 79 PASS (`final-error-state-core/fast.xml`). 기존 utcnow DeprecationWarning 2건 |

검사 수는 서로 중복되므로 합산해 독립 테스트 수라고 주장하지 않는다. GPU 진입을 위한 환경 조사는 테스트 반복 점수에 넣지 않았다.

## 실제 Provider 및 자원 관측

처음에는 Commit 여유 약 21.2GiB, 이후 약 20.0GiB로 Cold 24GiB 조건에 부족했다. 모든 서버의 모델은 미로딩이었다. 학습 명령줄은 관측되지 않았다.

이후 Commit 여유가 26.33GiB, RAM 여유 19.17GiB로 회복되어 실제 제품 선택 경로를 실행했다. 기본 설정은 11434였지만 resolver가 11437/v1을 선택했고, 기존 서버를 재사용했다. 새 서버나 별도 PowerShell 진단 launcher를 실행하지 않았다.

- 모델 digest: `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe`.
- Provider: `0.40.15-iris-parser1`, 서버 PID 47676.
- `/api/ps` 실제 context: **131072**, MXFP4, size_vram 12,792,511,854 bytes.
- 현재 프로세스 환경: Q8_0, Flash 1, Parallel 1, Max Loaded 1, NO_CLOUD 1, CUDA EAGER.
- 실행 파일 및 native DLL hash 일치. 현재 runner 명령줄의 131072/parallel1/Q8 K·V/Flash on 확인.
- 실제 로딩 후 임시 4096을 유지하지 않고 131072를 읽었다. 이 경우 예산은 reserve16384 + margin4096을 제외한 110592, 스키마 차감 전이다.

근거: `product-selection.json`, `product-live-02.json`, `product-live-03.json`, `product-live-04.json`, `allocation-lifecycle.json`. 검증 종료 시 이 검사에서 로딩한 11437의 모델만 언로드하여 시작 전 상태로 돌렸다. 서버는 종료하지 않았고, 실제 할당 null 및 MODEL_UNLOADED 갱신을 확인했다. 다른 서버의 모델은 언로드하지 않았다.

## 실제 제품 대화 검사 — 실패와 미실행을 보존

`product_probe.py`는 `MainWindow(test_mode=False)`, 일반 모델 선택 및 `_on_user_text`→dispatcher→실제 Engine/Sidecar 경로를 사용한다. 임시 DB/Wiki/Core home을 사용하며, 외부 초기 설정 동작을 피하려고 startup gate만 생략했다. History 타이머는 켜 둔다. 따라서 전체 설치 wizard/부팅 smoke를 대체하지는 않는다.

첫 실행과 진단 실행은 메시지 저장 전 WebEngine 초기화에서 종료됐다. 원인은 검증 harness의 `QApplication([])`였다. 제품 진입점과 같이 `QApplication(sys.argv)`로 바꾸자 실제 대화 경로까지 진행했다. 실패한 로그·진단 trace·격리 데이터 경로를 보존했다. 해당 실행들은 성공한 추론으로 집계하지 않는다.

첫 실제 대화 요청 `Reply exactly: READY`는 Provider 요청 전에 **No module named PyQt6**로 실패했다. 새 프로필 준비 코드가 설치 lock helper를 재사용하면서 Qt를 간접 import한 것이 원인이다. Qt 없는 Sidecar 계약을 재현한 뒤 같은 OS 잠금을 Qt 의존 없이 사용하도록 수정했다. 오류 상태도 MODEL_LOADING에 남지 않고 RUNTIME_BLOCKED로 전달하도록 정리했다. 실패 근거는 `product-live-04.json`의 실행 기록이며, 응답은 성공하지 않았다.

수정 후 재검사에서는 다음 이유로 추론하지 않았다 (`product-live-final.json`).

- Commit 여유 **9.40GiB**, Warm Start 요구 **10GiB** 미달.
- 기본 11434에 `nomic-embed-text:latest`가 로딩되어 다른 서버 로딩 보호 조건에 걸림.

이는 실패 후 일반 앱의 History 작업이 기본 endpoint를 사용한 누락도 드러냈다. History가 선택 프로필 endpoint를 따르도록 CPU 회귀를 추가해 수정했다. 이미 다른 서버에 로딩된 모델을 임의로 종료하거나 보호 기준을 낮추지는 않았다.

따라서 **일반 대화 1회 성공, 실제 local_read_file 도구 호출, 그 결과를 이용한 후속 추론, 실제 Usage Tooltip의 종단 일치**는 최종 소스에서 NOT_RUN/PENDING이다. 로딩 성공·CPU fixture 성공을 이 항목의 대체 근거로 사용하지 않는다.

## IDE 실제 제품 검사

현재 설치본과 소스 bundle SHA256 모두 `64c792e11a858b4eea0d15327255957cfc41410c43bcda7f2ba825fee19ca9f2`였다. TypeScript 5.9.3 manifest는 같지만 설치본 lib 디렉터리가 누락됐다. 기존 업데이트 경로에서 누락된 120개 파일만 복원한 뒤 모두 hash 일치를 확인했다.

실제 설치 경로 `C:/Users/kwakm/.iris-light/runtimes/iris-ide`로 실행했다. 사용자 데이터와 runtime state, 작업 폴더는 격리했다.

| 대표 경로 | 결과 |
|---|---|
| TodoList.tsx 생성→편집기 열기 | success / opened / visible / content_match |
| App.tsx 연속 생성→편집기 열기 | success / opened / visible / content_match |
| TodoList.tsx 내용 수정→readback | success / opened / visible / content_match |

`ide-app-results.json`, `ide-product.log`, `ide-editor.png`에 근거가 있다. 해당 실행 로그에는 이전 tsserver.js 누락이나 Monaco state 예외가 관측되지 않았다. 모든 IDE 사용 시나리오나 이전 오류 전체의 인과관계까지 검증했다는 뜻은 아니다.

## 별도 잔여 작업 및 Phase 02 인계

1. 자원이 충분하고 다른 서버 로딩/학습 충돌이 없을 때, 일반 UI에서 GPT-OSS 선택 후 대화와 파일 읽기 도구 턴을 각각 한 번 완료한다. UI/Core/Provider 할당, high 전송, 실제 usage, 생성→도구→후속 생성 동안 임베딩 예약을 함께 확인한다.
2. 실제 대화 완료 뒤 History backlog가 처리되고, 다음 턴에서 필요한 재로딩에도 Cold/Warm 보호가 적용되는지 확인한다. 현재 CPU backlog 계약은 통과했으나 최종 GPU coexistence는 보류다.
3. 새 머신 배포에서는 검증 Provider 바이너리/native payload가 있어야 한다. 현재 `.tmp`의 검증 실행 파일을 제거하면 자동 준비는 setup 필요 오류로 차단된다. 배포 패키징을 별도 검증하기 전 이를 보편적 설치 완료로 표시하지 않는다.

학습/QLoRA, IRIS-Model 저장소 수정, 다른 모델 비교, Q4/Q8/F16 비교, 컨텍스트 탐색, 전체 pytest, 공식 benchmark, stress test, 전역 GPU Scheduler는 실행하지 않았다. 승인 필요한 전체 재설치나 전역 환경 변경도 하지 않았다. 원래 사용자의 작업 및 초기 dirty 파일은 보존했다.
