# 네이티브 도구 경계 수정과 초기 평가 계속

> 후속 상태: 초기03은87개 기록에서 Java 채점 경계 오류로 중단했다. 기존 결과를 보존하고 [recovery-04](../recovery-04/README.md)에서 남은84개를 계속한다. 아래171개 계획은 당시 이력이다.

2026-12-02 KST. Ollama 파서·메모리·Linux SWE 복구는 [recovery-02](../recovery-02/README.md)에 있다. 이 단계는 초기 평가 중 발견한 IRIS 공식 평가 어댑터 경계를 수정했다.

## 발견과 중단

`wave19-initial-02`의 τ² C에서 문자열 인자가 공식 `ToolCall`로 전달되어 Pydantic dictionary validation 오류가 났다. 모델이 잘못된 인자를 생성한 것은 사실이지만, native runtime이 거부할 envelope를 어댑터가 먼저 공식 환경에 보내는 것이 시스템 결함이었다. 원본은 SYSTEM/BLOCKED/score=null로 보존한다.

10:04:54 KST에 이 작업 소유 runner만 중지했다. 그때26개 완료 기록이 저장됐고 다음 IFEval B1332 요청이 진행 중이었다. 해당 미완료 요청은 연결 취소됐으며 서버 로그의 이 시각 HTTP500은 `cancel task`와 `all slots are idle`을 동반한다. 파서 재발로 분류하지 않는다. 이 요청의 최종 응답·usage는 없으므로 unknown이다. [중단 기록](../recovery-02/checkpoint-stop.json).

이전 initial01의3개와 initial02의26개, 총29개 원본은 SHA256을 고정했다. 완료한 항목은 재실행하지 않는다. 취소된 미완료 IFEval B1332를 포함한171개를 새 `wave19-initial-03`에서 이어간다. 한 요청의 취소 후 재개를 숨기지 않으며, 낮은 점수를 바꾸기 위한 재응답은 없다. 원본의 `attempt`/`retried`는 run 내부 기준이고, 새 결과 사본의 `prior_incomplete_attempt`가 run 사이의 이력을 연결한다.

## 최소 수정과 검증

모델 출력에서 `tool_call` envelope를 미리 풀던 변환기를 제거했다. `NativeStepDriver`는 실제 native 업무 도구 콜백이 도착했을 때만 공식 driver에 호출을 전달한다. 내부 검색, schema 검증 실패, 거부된 batch는 기존 IRIS 루프 안에 남는다. 콜백의 실제 인자와 실행 순서를 사용하므로 native의 JSON normalization 규칙을 어댑터에서 중복 구현하지 않는다. 각 공식 응답 ID는 실제 콜백과 연결되며 원래 Provider 응답은 모델 호출 ledger에 보존한다.

Agent나 추론 루프를 새로 만들지 않았다. 네이티브가 실제로 요청한 업무 호출마다 공식 환경 결과를 돌려주고 같은 native turn을 계속한다. 별도 도구 이름·인자 객체 검사로 task grant 경계를 유지한다. 공식 자료나 checker는 변경하지 않았다.

- [실패 회귀 검사](native-boundary-before.txt): 문자열 인자가 공식 호출로 새는 문제 재현.
- [69개 관련 검사](core-checks.txt): 실제 dispatch 순서, 도구 결과 ID, grant, malformed envelope 거부, native normalization, 기존 core 회귀 통과.
- [실제 B/C 왕복](native-live-gate.json): 각2회 모델·1회 도구, 실제 반환 receipt 검증. [재현 스크립트](verify-native.py).
- [공식 smoke](smoke.log): BFCL multi-turn C는 공식 accuracy0, τ² C는 CONTEXT 미채점. 환경/시스템 오류를 점수로 바꾸지 않음.
- [수정 diff](native-dispatch.patch), [동결 프로필](initial-profile.json).

## 실행과 보존

10:15 KST 초기03을 시작했다. 실행은 기존 CLI를 문항 단위로 호출한다. 완료 체크포인트 사이에 STOP 파일과 시간 상한을 확인하여 이후 문제를 안전하게 멈출 수 있다. 새 source snapshot과 manifest를 보존하고 다른 run의 점수를 합산하지 않는다. 첫 실제 τ² C initial 문항은 official reward0으로 끝나 실제 공식 경로도 검증됐다.

```powershell
Set-Location 'C:\Users\kwakm\Desktop\Cusor-Project\Project-IRIS-Light-main'
.venv\Scripts\python.exe docs/code-review/wave19/recovery-03/continue-initial.py
```

[선택 계획과 이전 파일 hash](continuation-plan.json), [정확한 CLI argv](initial-commands.json), [진행 로그](initial.log). 실행 중 프로필·코드를 변경하지 않는다. 새 run 누적 예산19,000초와15:45 KST 작업 예약 한도를 함께 적용한다. 원래 전체 운영 상한15:58 KST 전에 보고 시간을 남긴다. 후속 승인된 실행 창에서는 스크립트의 `--deadline`과 누적 `--time-budget`을 명시할 수 있지만, 원본 코드·프로필·완료 결과는 변경하지 않는다.

중지하려면 `.tmp/iris-benchmark/runs/wave19-initial-03/STOP`을 만들면 다음 문항 묶음 전에 멈춘다. 이미 실행 중인 문항은 강제 취소하지 않는다. 재개 전에 STOP 파일을 제거하고 같은 profile/run ID를 사용한다. Provider/SYSTEM/EVALUATOR 또는 SWE 환경 오류가 나오면 다음 묶음 전에 진단을 위해 중지한다.

현재 **PILOT_READY=PASS(검증한 복구 프로필), FORMAL_READY=BLOCKED**다. 전체 정식 평가의 sampling/seed gate를 낮추지 않았다. Smoke와 서로 다른 run의 점수를 합쳐 성능 개선율을 만들지 않는다.
