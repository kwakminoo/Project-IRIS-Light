# BFCL 언어별 채점 경계 수정과 초기 평가 재개

> 후속 감사로 초기04를66개에서 중단했다. BFCL C 단일 응답의 호출 묶음 수집 결함을 수정하고 [recovery-05](../recovery-05/README.md)에서 남은18개만 이어간다. 아래84개 계획은 당시 이력이다.

2026-12-02 KST. [Ollama·메모리·SWE 복구](../recovery-02/README.md)와 [네이티브 dispatch 수정](../recovery-03/README.md) 후, 초기03을87개 기록에서 안전하게 중단했다. Java B의 공식 AST 채점에서 `KeyError: 'string'`이 발생했다. 해당 SYSTEM 결과와 Java C의 CONTEXT 결과는 보존하며 재평가하지 않는다. 이 중단에는 진행 중 요청 취소가 없다.

## 원인과 최소 수정

BFCL 공식 loader는 모델 입력용 Java/JavaScript 함수 설명에 언어별 힌트를 넣으면서 파라미터 타입을 문자열로 변환한다. 공식 AST checker에는 변환 전 타입이 필요하다. 어댑터가 입력용 설명을 그대로 채점에 넘긴 것이 원인이었다. `bfcl_adapter.py`의 AST 분기에서 `include_language_specific_hint=False`로 채점용 항목을 읽고 언어에 맞는 ReturnFormat을 사용한다. 공식 checker·데이터·모델 응답은 수정하지 않았다.

- [수정 전 재현](language-before.txt): 독립 합성 Java/JavaScript 사례 모두 동일 오류.
- [수정 후 회귀](language-after.txt): 두 언어의 정답과 오답을 각각1/0으로 채점한4개 검사 통과.
- [실제 모델 검사](language-live.jsonl): Java/JavaScript × B/C4건 모두 공식 accuracy1, Provider 오류 없음.
- [69개 관련 코어 검사](core-checks.txt): 모두 통과.
- [실행 가능한 합성 검사](verify-language-contract.py): 공식 벤치마크 문항 재시도와 별개다.

## 실행 계약

기존 initial01의3개, initial02의26개, initial03의87개, 총116개 기록을 SHA256으로 잠갔다. 남은84개만 `wave19-initial-04`로 계속한다. 코드 hash는 `943ad2f8915b885ae56a9d792ae706de2f76d441d8ff2b9f92df0b5ad014ee34`다. 코드가 다른 실행끼리 점수는 합산하지 않으며200개 계획의 실행 coverage만 연결한다. 기존 FAIL/BLOCKED는 새 점수로 교체하지 않는다.

[이전 원본 hash와 제외 목록](continuation-plan.json), [동결 프로필](initial-profile.json), [실제 CLI argv](initial-commands.json), [실행 로그](initial.log). 새 실행은11:59 KST에 시작했고 누적12,000초 및15:45 KST 예약 한도를 적용한다. 사용자 후속 실행 요청을 포함한 이번 복구 작업의7시간 운영 상한15:58 KST 전에 보고 시간을 남긴다.

RAM 부족과 CONTEXT 예산 차단은 다른 원인이다. 모델32768 context에서 생성16384와 안전여유1024를 예약하는 고정 계약은 유지한다. 현재 **PILOT_READY=PASS(복구 프로필), FORMAL_READY=BLOCKED**이며 sampling/seed 검증이 없는 상태에서 full gate를 우회하지 않는다.

## 재개 및 재생성

```powershell
Set-Location 'C:\Users\kwakm\Desktop\Cusor-Project\Project-IRIS-Light-main'
.venv\Scripts\python.exe docs/code-review/wave19/recovery-03/continue-initial.py --recovery recovery-04 --time-budget 12000
.venv\Scripts\python.exe docs/code-review/wave19/recovery-02/summarize-results.py recovery-04
```

완료한 항목은 건너뛴다. 서버 시작·모델 preload·환경 복원은 [재현 가이드](../recovery-03/reproduction-resume.md)의 공통 준비 절을 따른다. 과거 initial03 실행 명령을 현재 코드로 재개하지 않는다. STOP 파일은 새 run 디렉터리에 만들며 다음 문항 묶음 전에 중지한다. 새로운 실행 창에서는 `--deadline`과 누적 `--time-budget`을 명시하되 프로필과 문제별 제한은 바꾸지 않는다.

원본 공식 채점·도구·응답·로그와17개 파일의 source snapshot은 `.tmp/iris-benchmark/runs/wave19-initial-04`에 보존한다. 대용량 원본 디렉터리는 Git에서 제외되므로 별도 백업이 필요하다. 초기03의 SWE scaffold 및 다른 미검증 범위는 [남은 범위 감사](../recovery-03/remaining-audit.md)에 있다.
