# 초기04 재현·재개

모델 digest, 로컬 Ollama 패치 binary 및 native payload hash, 코드 hash, 데이터 revision, 평가 패키지와 공식 Docker image ID를 동결했다. [환경 준비](../recovery-03/reproduction-resume.md), [새 프로필](initial-profile.json), [이전116개 원본hash](continuation-plan.json)를 사용한다. 이전 initial01/02/03의 실행 명령을 현재 코드로 다시 실행하지 않는다.

```powershell
Set-Location 'C:\Users\kwakm\Desktop\Cusor-Project\Project-IRIS-Light-main'
& .\docs\code-review\wave19\recovery-02\start-runtime.ps1
Invoke-RestMethod http://127.0.0.1:11436/api/version
Invoke-RestMethod http://127.0.0.1:11436/api/ps
```

`/api/ps`가 비어 있으면 공통 준비 가이드의32768 context preload를 실행한다. 추론 중인 모델을 unload/reload하지 않는다. 현재 재개 명령은 다음과 같다. 원본 항목이 모두 있으면 모델을 부르지 않고 건너뛴다.

```powershell
.venv\Scripts\python.exe docs/code-review/wave19/recovery-03/continue-initial.py --recovery recovery-04 --time-budget 12000
```

기본 마감은2026-12-02 15:45 KST다. 미실행 항목이 남은 채 운영 창을 종료했고 사용자가 후속 실행을 지시한 경우에만 새 창을 정한다. 예산은 run의 누적 사용시간을 포함한다.

```powershell
$benchmarkState = Get-Content .tmp/iris-benchmark/runs/wave19-initial-04/time.json -Raw | ConvertFrom-Json
$benchmarkBudget = [int][Math]::Ceiling($benchmarkState.elapsed_seconds) + 10800
$benchmarkDeadline = [DateTimeOffset]::Now.AddHours(3).ToString('o')
.venv\Scripts\python.exe docs/code-review/wave19/recovery-03/continue-initial.py --recovery recovery-04 --deadline $benchmarkDeadline --time-budget $benchmarkBudget
```

다음 묶음 전 중지는 `.tmp/iris-benchmark/runs/wave19-initial-04/STOP` 파일로 요청한다. 재개 전 해당 STOP만 제거한다. 이미 완료한 FAIL/BLOCKED도 불변이며, 낮은 점수를 바꾸려고 삭제하거나 새 run에서 다시 풀지 않는다. initial02의 미완료 요청 취소 이력은 [initial03 계획](../recovery-03/continuation-plan.json)에 남아 있다.

## 추론 없는 보고서 갱신

```powershell
.venv\Scripts\python.exe docs/code-review/wave19/recovery-02/summarize-results.py recovery-04
.venv\Scripts\python.exe docs/code-review/wave19/recovery-04/audit-all-runs.py
```

두 명령은 데이터 선택·중복·코드/프로필·이전hash를 검사한다. runner가 저장 중이면 보고서 일관성 검사 실패가 날 수 있으므로 체크포인트 후 다시 실행한다. 원본 `items/*.json`이 기준이며 요약과 CSV는 파생 자료다. 공식 응답·채점·patch·Docker 로그와 source snapshot은 `.tmp/iris-benchmark/runs`에 보존한다. 이 디렉터리와 대형 데이터·이미지·모델은 Git에 포함하지 않는다.

69개 코어 검사와 합성 실제 모델 검증은 이미 통과했다. 코드/환경이 같은 재개에서 점수 표본을 재사용한 smoke는 추가하지 않는다. 원래 설치된 Ollama11434에 이 패치를 반영하지 않았고, 다른 PC에서 완전한 재현은 검증하지 않았다. 동일 seed 요청도 과거 smoke에서 출력이 달랐으므로 bitwise 재현을 보장하지 않는다. full은 현재 프로필의 sampling/formal gate로 차단되며 우회 명령은 없다.
