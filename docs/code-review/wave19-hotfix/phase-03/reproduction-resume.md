# 재현 및 재개

현재 run: `wave19-hotfix03-essential-01`. 고정 계획60문항 × B/C =120건. 공식 완료0, NOT_RUN120. 별도 합성 smoke 실패를 공식 문항 점수에 포함하지 않는다.

## 안전한 재개 명령

Windows Commit 여유가 회복되고 IRIS-Model 학습이 없을 때 실행한다. 스크립트가 먼저 Windows/WSL 프로세스, 다른 서버의 모델, 실제128K/Q8 runner, digest/binary/source hash를 읽고 확인한다. warm start에는10GiB, 개별 모델 호출 전에는8GiB Commit 여유를 요구한다. 현재 자원 상태에서 호출하면 사전 검사만 수행하고 종료한다.

```powershell
Set-Location 'C:\Users\kwakm\Desktop\Cusor-Project\Project-IRIS-Light-main'
.venv\Scripts\python.exe -X utf8 docs/code-review/wave19-hotfix/phase-03/resume.py --execute
```

추론 없는 확인은 `--execute`를 생략한다. 평가가 시작되면 기존 RunStore가 각 item을 즉시 저장하며 완료한 PASS/FAIL/BLOCKED는 다시 실행하지 않는다. 시작 전 source hash가 다르면 중단한다. 기존 프로필/manifest를 새 코드에 맞춰 덮어쓰지 말고 새 run ID로 준비한다. 평가 결과가 낮아도 prompt/schema를 바꿔 같은 문제를 반복하지 않는다.

전체 운영 상한은 누적14400초다. 예산을 소진하면 정상 종료하며 NOT_RUN을 남긴다. 안전 gate 외에 Provider 오류도 circuit breaker로 중단한다. 공통 파서/CUDA/OOM, provider/digest 변경, 채점 오류, 새 학습 프로세스가 확인되면 추가 GPU 추론을 보류한다. 현재 helper는 실행 직전 학습 여부와 호출 전 Commit을 검사한다. **다른 사용자가 실행 도중 새 학습을 시작하는 상황을 지속적으로 감시하는 학습 스케줄러는 아니다.** 평가 운영 창에는 학습을 동시에 시작하지 않는다.

모델이 자연 만료되어11437에서 내려갔다면 먼저 위 읽기 전용 검사를 수행한다. 학습/다른 모델이 없고 cold-load Commit24GiB 이상인 경우에만 기존 guarded launcher를 사용한다. launcher가 거부하면 보호 기준을 낮추거나 사용자 프로세스를 종료하지 않는다.

```powershell
pwsh -File docs/code-review/wave19-hotfix/phase-01/start-verified.ps1
.venv\Scripts\python.exe -X utf8 docs/code-review/wave19-hotfix/phase-03/resume.py --execute
```

`-LaunchIris`는 필요하지 않다. 사용자 기본11434 모델/설정은 변경하지 않는다. MK1 모델을 Base 태그에 덮어써서 Simulator/Judge까지 바꾸지 않는다.

## CPU 검사와 보고서 재생성

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
.venv\Scripts\python.exe -m pytest tests/test_wave19_hotfix_phase03.py tests/test_wave19_benchmark_provider.py tests/test_wave19_benchmark_adapters.py tests/test_wave19_benchmark_core.py tests/test_wave19_native_driver.py -q -p no:cacheprovider
.venv\Scripts\python.exe -X utf8 docs/code-review/wave19-hotfix/phase-03/build_report.py
.venv\Scripts\python.exe -X utf8 docs/code-review/wave19-hotfix/phase-03/check_artifacts.py
```

`build_report.py`는 durable item에서 JSONL/CSV/JSON coverage를 재생성한다. 모델을 호출하지 않는다. 현재 Markdown은 이번 보류 시점 보고서이므로 실제 평가를 재개한 뒤에는 새로운 결과와 관측 시각에 맞춰 분석·판정을 갱신해야 한다. script는 전 문항이 저장돼도 자동 WAVE2_READY를 주지 않는다.

최초 준비용 `prepare.py`는 이미 동결된 selection/profile을 덮어쓰지 않도록 거부한다. 새 run을 준비할 때 현재 산출물을 보존한다. `smoke.py`도 기존 workspace를 재사용하지 않는다. 이번 합성 실패를 성공으로 교체하기 위한 반복은 하지 않는다. 실제 통합을 추가로 확인할 때 별도 evidence ID/workspace 및 자원 관측을 두고 이전 실패를 유지한다.

## 원본과 백업

- canonical manifest/items: `.tmp/iris-benchmark/runs/wave19-hotfix03-essential-01/`
- 현재 코드: `.tmp/iris-benchmark/phase03-source.zip`, hash는 source-identity.json
- 합성 증거: `.tmp/iris-benchmark/phase03-smoke/`, `live-smoke.json`
- 공식 source/dataset/checker venv/Linux image/spec: 기존 `.tmp/iris-benchmark/` 아래 자산. revision/hash는 canonical manifest와 dataset manifest
- 기존200건: `wave19-initial-01`~`05`, recovery05의 C17 caveat 포함. 삭제/재채점/원본 교체 없음

`.tmp`는 Git 제외 자산이므로 다른 PC 재현에는 별도 백업이 필요하다. environment JSON의 로컬 경로만으로 image/dataset/installed Core를 복구할 수 있다고 주장하지 않는다. seed 결정론, 다른 PC 재현, peak VRAM은 미검증이다. 이번 작업은 원격 push/배포나 사용자 프로세스 종료를 하지 않았다.
