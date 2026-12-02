# Ollama 복구 2차 및 미실행 평가 재개

> 이후 업데이트: initial02에서 native 도구 전달 경계 결함을 발견해26개 완료 결과를 보존하고 중지했다. 수정·69개 검사·실제 모델 검증 후 [recovery-03](../recovery-03/README.md)에서 남은171개를 계속한다. 아래는 이 복구 단계의 이력이다.

2026-12-02 KST. 08:58에 재조사를 시작했다. 이번 작업의 보수적인 종료 상한은 15:58 KST다. 사용자가 페이지 파일 설정 후 직접 재시작했고, 09:10에 작업을 이어갔다.

## 순서와 검증

1. 메모리 차단 재현: 모델을 올리면 Commit 여유가 17GiB에서 약1.2GiB로 감소했다. [변경 전](memory-load-baseline.json).
2. 파서 실패 재현/최소 수정: 공식 Ollama v0.40.15 소스에서 배열·freeform·잘못된 escape·잘린 JSON 4종 검사 실패 후 수정. 전체 Harmony 검사 통과. [실패](parser-before.txt), [통과](parser-after.txt).
3. 사용자 메모리 조치 확인: 페이지 파일 초기32768MB/최대49152MB, 재시작 후 Commit limit 약79GiB. [관측](memory-after-user-restart.json).
4. 실제 복구 gate: 두 차례 reload+도구 round trip, B/C 파일 수정+명령 검증, 4,000토큰 이상 긴 입력 통과. 로드 상태 Commit 여유 약37–40GiB. [실측](runtime-gate.json).
5. 공식 smoke 후 미실행197회 재개. [사전 계획](continuation-plan.json). 이전3개 완료 레코드는 재실행하지 않으며 새 프로필의 결과와 합산하지 않는다.

C 합성 gate의 첫 호출은 생성16,384 및 length 종료였고 기존 IRIS 루프가 같은 작업 예산 안에서 이어서 완료했다. 전체 C는5회 모델/3회 업무 도구 호출이었다. 이를 모든 요청이 한 번에 성공한 것으로 표현하지 않는다.

## 파서 수정의 의미

설치된 Ollama와 모델 가중치는 변경하지 않았다. 공식 소스 commit `02480ca2a47153e1f9c31cbe1e05536da97ce1ba`의 Go 서버만 로컬 수정 빌드했다. 버전은 `0.40.15-iris-parser1`, loopback 포트11436이다. 기존 설치의 CUDA/llama-server payload를 junction으로 재사용한다. 새 Agent나 추론 엔진은 만들지 않았다.

- 도구 schema가 없는 요청에서 나온 tool-like body는 실행하지 않고 원문 content로 보존한다.
- JSON으로 해석할 수 없는 도구 인자는 보정·실행하지 않고 원문 content로 반환한다. 정상 JSON 도구 호출은 기존 경로를 유지한다.
- HTTP500으로 응답 전체를 버리는 문제를 줄이는 수정이다. 모델의 잘못된 도구 출력 자체를 올바른 답으로 고치는 기능은 아니다. 최종 평가는 그대로 공식 checker에 맡긴다.
- [소스 patch](harmony-parser-recovery.patch), [실행 가능한 Go 회귀 검사](parser-regression_test.go)를 보존했다. 합성 live probe에서는 해당 branch 재현을 확정하지 않았다. 이후 실제 SWE B smoke에서 잘못된 JSON 인자가 발생했고, 서버가 `malformed tool arguments preserved as content`를 기록하며 HTTP500 없이 반환했다. 잘못된 명령은 실행되지 않았고 공식 결과는 모델 실패 0점이다.

[Ollama 공식 이슈](https://github.com/ollama/ollama/issues/12884)에도 잘못된 tool body가 HTTP500으로 전체 응답을 잃는 문제가 보고돼 있다. 이 빌드는 공식 출시 수정본이 아니라 이 작업의 명시적인 로컬 패치다. 기존 결과와 비교할 때 Provider 조건 변경을 표시해야 한다.

## 실제 프로필

동일 GPT-OSS20B MXFP4 digest, context32768, High, generation16384, 여유1024, Parallel1, KVf16, compression off. 서버 로그에서 max-loaded1, default keep-alive30m, no-cloud true를 확인했다. [프로필](recovery-profile.json), [환경/실행 파일 hash](environment-manifest.json).

Seed123 전달과 소스 경로는 확인했으나 백엔드 결정론 검증은 여전히 별도다. 현재 formal_ready=false를 유지하며 full gate를 우회하지 않는다. 초기 실행은 관측 프로필의 pilot이다.

## 함께 수정한 통계

이전 최종 감사에서 확인한 JSON `error` 반환의 도구 실패 누락을 BFCL/τ² 공통 통계 경로에서 수정했다. 반환 내용이나 공식 점수는 바꾸지 않는다. 실패 검사부터 작성한 뒤 관련 core 검사 **67 passed**를 확인했다. 이전 원본 통계는 소급 변경하지 않았다. [검사](core-checks.txt).

## 보존과 재현

빌드 소스는 `.tmp/iris-benchmark/ollama-recovery-source`, 실행 파일은 `ollama-recovery-bin`, 로컬 Go/LLVM 도구는 `toolchain`에 있다. Go 및 LLVM archive의 공식 다운로드 digest를 검증했다. 제품 requirements 또는 시스템 PATH에는 추가하지 않았다.

소스에서 `harmony-parser-recovery.patch`를 적용하고 Go 검사를 `harmony/iris_recovery_test.go`로 복사한다. Go와 C 컴파일러를 해당 명령의 PATH에만 지정한 뒤 다음 순서로 재현한다.

```powershell
go test ./harmony -count=1
go build -trimpath -ldflags '-s -w -X=github.com/ollama/ollama/version.Version=0.40.15-iris-parser1 -X=github.com/ollama/ollama/server.mode=release' -o ../ollama-recovery-bin/ollama.exe .
```

새 실행에서는 binary hash와 native payload hash를 다시 기록해야 한다. 기존 run의 manifest를 변경하지 않는다. 대용량 source/toolchain/모델/Docker image는 Git에 추가하지 않는다. 이 복구는 앞선 승인 거부를 우회한 것이 아니라, 사용자의 후속 복구 요청과 직접 수행한 메모리 조치 후 별도 빌드를 검증한 것이다.

## SWE Windows 채점 경계 복구

메모리 gate가 열린 뒤 Windows 공식 harness import에서 `resource` 모듈 부재가 드러났다. 공식 코드를 고치지 않고, 채점만 고정 Linux Docker 이미지에서 수행하도록 연결했다. IRIS Agent 실행은 기존 Windows Core를 유지한다. 경계 계약 실패를 먼저 확인한 뒤 관련 core 검사 **68 passed**를 기록했다. [실패](swe-boundary-before.txt), [검증](core-checks-swe.txt).

공식 `make_test_spec`으로 준비한 spec의 SHA256과 공식 instance image ID를 프로필에 고정했다. 준비 단계에서만 공개 저장소 의존성을 가져왔고, 모델 작업과 최종 채점은 network disabled다. 모델 컨테이너는 4GiB/2CPU/256PID, host mount 없음이다. 공식 채점기는 모델 종료 후에만 정답 test patch에 접근한다. Docker socket은 신뢰된 채점 helper에만 제공하며 모델에는 노출하지 않는다. helper와 작업 컨테이너는 각 실행의 고유 이름으로 정리한다.

`wave19-recovery-swe-02`에서 B/C 모두 공식 `completed=true`, `resolved=false`를 받았다. B는8회 모델/7회 도구, C는12회 모델/10회 도구를 호출했지만 양쪽 실제 `model.patch`는0바이트였다. 답변의 패치 설명은 저장소 수정과 다르다. 결과를 환경 실패로 숨기지 않고 MODEL 0점으로 보존했다. [실측](swe-smoke.log), [이미지/의존성](swe-image-plan.json), [패키지](swe-linux-packages.txt).

## 이미지 준비 후 메모리 회수

공식 이미지6개를 미리 받으면서 Docker WSL의 회수 가능한 파일 캐시가 약20GiB까지 증가했다. 모든 smoke가 끝난 뒤 한 차례 Linux `drop_caches=3`을 실행했다. 사용자 프로세스·컨테이너를 중지하거나 WSL 설정을 변경하지 않았다. 첫 `sysctl` 명령은 유틸리티 부재로 실패했고 동일 커널 인터페이스에 직접 써서 성공했다. [전후 기록](cache-reclaim.json).

09:43 KST 호스트 실측은 RAM available 약22.6GiB, Commit 여유 약33.6GiB였다. 초기 평가 중 반복적인 캐시 삭제는 하지 않는다. 이 작업은 메모리 누수 수정이 아니라 준비 단계에서 남은 파일 캐시의 일회 회수다.

## 초기 평가 재개

09:44 KST `wave19-initial-02`를 시작했다. [프로필](initial-profile.json), [정확한 argv](initial-commands.json), [진행 로그](initial.log). 먼저 이전 BFCL B와 짝인 미실행 C 하나를 수행하고, 나머지98문제의 B/C 196회를 이어간다. 이전3개 원본 SHA256, 새 코드 hash, 정확히197개라는 집합 계약을 실행 전에 검사했다. 기존 run과 점수 모집단을 합치지 않는다. 새 run의 시간 예산은21,000초이며 작업 전체15:58 KST 상한도 유지한다.

런타임·코드·프로필은 초기 실행 동안 동결한다. `formal_ready=false`를 유지하므로 전체 정식 평가를 시작하는 근거로 사용하지 않는다. Smoke 기록은 초기 표본에 포함하지 않는다.
