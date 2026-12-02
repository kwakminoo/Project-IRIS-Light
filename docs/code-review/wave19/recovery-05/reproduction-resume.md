# 최종 초기 표본 재현·재개

현재 코드에 맞는 run은 `wave19-initial-05`다. [서버·환경 준비](../recovery-03/reproduction-resume.md)의 공통 준비 절을 먼저 확인한다. 원본 설치11434 대신 검증한 로컬 패치 서버11436과 단일 모델32768 context를 사용한다. [동결 프로필](initial-profile.json), [이전182개 원본 hash](continuation-plan.json), 각 run의 manifest/source snapshot을 보존한다.

```powershell
Set-Location 'C:\Users\kwakm\Desktop\Cusor-Project\Project-IRIS-Light-main'
.venv\Scripts\python.exe docs/code-review/wave19/recovery-03/continue-initial.py --recovery recovery-05 --time-budget 7200
```

모든18개 기록이 있으면 추론 없이 건너뛴다. 완료한 FAIL/BLOCKED도 덮어쓰지 않는다. 기본 마감은2026-12-02 15:45 KST이며, 후속 승인된 실행 창에서 미완료가 남았을 때만 `--deadline`과 누적 `--time-budget`을 명시한다. 문제별 예산·프로필은 변경하지 않는다. 중지는 새 run의 STOP 파일로 다음 문항 묶음 전에 요청하며, 이전 run의 STOP은 역사 기록으로 유지한다.

```powershell
.venv\Scripts\python.exe docs/code-review/wave19/recovery-02/summarize-results.py recovery-05
.venv\Scripts\python.exe docs/code-review/wave19/recovery-04/audit-all-runs.py recovery-05
```

보고서 갱신은 추론이나 재채점을 하지 않는다. 원본 항목hash·중복·코드/프로필·고정 선택을 assert로 검사한다. 각 run의 score를 합산하지 않고 coverage만 연결한다. BFCL initial03/04의 C 단일 응답 경로는 [발견된 어댑터 결함](README.md)의 영향을 배제할 수 없어 해석 제한을 유지한다.

원본 공식 채점 출력·모델 응답·도구·patch·Docker 로그는 `.tmp/iris-benchmark/runs`에 있고 Git에서 제외된다. 코드17개 파일의 snapshot과 고정 revision을 함께 별도 백업해야 한다. 실제 모델 재현을 bitwise 보장하지 않으며, full은 sampling/seed 및 formal gate로 차단돼 있다. gate를 우회하는 명령은 제공하지 않는다.
