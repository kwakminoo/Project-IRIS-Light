# 복구 프로필 재현 및 재개

원본 사용자 Ollama 설치 대신, 검증한 로컬 수정 빌드11436을 사용한다. profile·실행 파일·native payload·코드·의존성·모델 digest가 달라졌으면 같은 run에 이어 붙이지 않는다. 공식 소스/데이터 pin과 Python 환경 복원은 [기존 환경 가이드](../reproduction-resume.md)의 준비 절을 따른다. 기존11435 서버 및 차단 판정은 과거 이력이다.

## 서버와 모델

```powershell
Set-Location 'C:\Users\kwakm\Desktop\Cusor-Project\Project-IRIS-Light-main'
& .\docs\code-review\wave19\recovery-02\start-runtime.ps1
Invoke-RestMethod http://127.0.0.1:11436/api/version
Invoke-RestMethod http://127.0.0.1:11436/api/ps
```

서버를 새로 시작했다면 `/api/version`에 응답한 뒤 진행한다. 이미 추론 중이면 unload/reload하지 않는다. 모델이30분 idle 후 만료되어 `/api/ps`가 비었다면 다음 preload를 사용한다.

```powershell
$body = '{"model":"gpt-oss:20b","stream":false,"keep_alive":"30m","options":{"num_ctx":32768}}'
Invoke-RestMethod http://127.0.0.1:11436/api/generate -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 180
Invoke-RestMethod http://127.0.0.1:11436/api/ps
```

정확히 한 개의 `gpt-oss:20b`, digest `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe`, 실제 context32768을 확인한다. 서버는 Parallel1/Max-loaded1/KVf16/Keep-alive30m/EAGER/No-cloud로 시작한다. 메모리는 각 작업의 결과에 기록한다. SWE의 별도 운영 gate는 disk120GiB 및 Commit 여유8GiB다.

설치된 runtime payload를 재사용하므로 `.tmp/iris-benchmark/ollama-recovery-bin/lib` junction 대상도 보존해야 한다. `start-runtime.ps1`은 실행 파일과 native payload hash가 바뀌면 중단하며 사용자 프로세스를 종료하지 않는다. Go 소스·회귀·빌드 방법은 [복구 기록](../recovery-02/README.md)에 있다.

## 초기03 계속하기

```powershell
.venv\Scripts\python.exe docs/code-review/wave19/recovery-03/continue-initial.py
```

이 스크립트는 기존29개 완료 결과의 hash와 새 코드 hash를 확인하고, 남은171개 집합에서 이미 완료된 항목을 건너뛴다. 완료된 FAIL/BLOCKED도 재실행하지 않는다. 중지하려면 `.tmp/iris-benchmark/runs/wave19-initial-03/STOP` 파일을 만들면 다음 문항 묶음 전에 멈춘다. 재개할 때는 이 파일이 있으면 제거한다. 진행 중인 문항을 임의로 강제 종료할 필요가 없다.

기본값은 이 작업의 운영 창인2026-12-02 15:45 KST와 누적19,000초다. 후속 실행을 새로 지시한 경우에는 새 운영 창과 누적 시간 예산을 명시한다. 다음 예는 최대5시간 창이며, 새 문항의 최악 실행시간을 예약할 여유가 없으면 더 일찍 멈춘다.

```powershell
$benchmarkState = Get-Content .tmp/iris-benchmark/runs/wave19-initial-03/time.json -Raw | ConvertFrom-Json
$benchmarkBudget = [int][Math]::Ceiling($benchmarkState.elapsed_seconds) + 18000
$benchmarkDeadline = [DateTimeOffset]::Now.AddHours(5).ToString('o')
.venv\Scripts\python.exe docs/code-review/wave19/recovery-03/continue-initial.py --deadline $benchmarkDeadline --time-budget $benchmarkBudget
```

누적 예산은 profile의 문제별 호출·토큰·시간 제한과 별개다. 원본 manifest를 수정하지 않는다. 초기02의 취소된 미완료 요청 이력은 [continuation-plan.json](continuation-plan.json)에 보존했다. 완료 결과를 지우거나 새로운 점수로 교체하지 않는다.

## 보고서 재생성과 검증

```powershell
.venv\Scripts\python.exe docs/code-review/wave19/recovery-02/summarize-results.py recovery-03
```

이 명령은 선택 집합, 중복, 코드·프로필 동일성, 이전 원본hash를 assert로 확인하고 메타데이터 결과/CSV/coverage/동일 문항 비교를 만든다. runner가 체크포인트를 쓰는 순간이면 일관성 검사에서 중단하므로 저장 완료 후 다시 실행한다. 모델 추론·재채점은 하지 않는다.

원본 `runs/*/items/*.json`이 authoritative이며 `summary.*`와 보고서는 파생 자료다. official grader 원문·모델 출력·도구 결과·모델 patch·Docker 로그는 `.tmp` 아래 보존한다. source snapshot도 각 run에 있다. 대용량 모델·데이터·이미지·toolchain은 Git에 넣지 않았다. 다른 PC에서는 이 자료를 별도로 보관하고 경로·이미지·모델 식별자를 재검증해야 한다.

69개 검사와 실제 native gate는 이미 통과했다. 코드·환경을 바꾸지 않은 단순 재개를 위해 benchmark 문제를 반복 검증하지 않는다. 문제가 재발하면 새 결과를 보존한 채 해당 경계부터 재현한다. `--stage full`은 현재 sampling/seed 및 formal gate에 막혀 있으며 이를 우회하는 명령은 제공하지 않는다.
