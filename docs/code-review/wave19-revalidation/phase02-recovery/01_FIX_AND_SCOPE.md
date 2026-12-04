# Phase 02 — 오류 수정 및 제한 재측정

2026-12-04 KST. 원본 `wave19-revalidation-phase02-original-01`을 보존하고 새 실행 `wave19-revalidation-phase02-recovery-01`에서 영향받은 BFCL C 미채점 6건만 다시 실행한다.

## 수정 및 단계별 검증

1. `BudgetExceeded`를 프록시 HTTP 400으로 전달한다. 영구적인 항목 예산 소진을 일시적인 provider 500 장애와 구분해 SDK/Core의 불필요한 재시도를 막는다. 실제 provider 오류는 기존 500 처리를 유지한다. 수정 전 예산 사례 2건 실패, 수정 후 관련 검사 25건 통과.
2. BFCL 공식 `make_json_serializable`을 재사용해 set 진단을 공식 저장 형식으로 변환한다. 점수·성공 여부·호출 사용량은 그대로 유지한다. 표준출력 전에 `official-result.json`을 원자적으로 저장한다. 수정 전 4건에서 set 직렬화 실패, 수정 후 0/1점 및 출력 단절 사례를 포함한 관련 검사 26건 통과.
3. 관련 Core 계약 검사 6건 통과. 실제 GPT-OSS 20B와 설치된 Core로 정상 응답을 확인한 뒤, 별도 합성 예산 소진 검사에서 거절 요청 1회, 약 3.1초 종료, auto-recovery 없음 확인. 합성 검사는 본측정 점수에 포함하지 않는다.
4. 변경된 소스를 원본 실행에 재개할 수 없다는 계약 실패를 먼저 확인했다. 새 실행의 manifest를 동결하고 원본과 대조하여 실행 ID와 수정 소스 해시 외의 추론 설정·제한·데이터·공식 평가기·설치 Core·패키지가 일치함을 확인했다.

검사는 총 57회 실행(중복 3건 제외 54개 사례)했다. 단계별 red/green 로그와 실제 모델 검사는 `.tmp/iris-benchmark/revalidation-phase02-recovery/`에 보존했다.

## 범위와 설정

- 재측정: `memory_kv_52-healthcare-22`, `memory_rec_sum_11-customer-11`, `multi_turn_long_context_43`, `memory_kv_153-notetaker-23`, `memory_rec_sum_148-notetaker-18`, `multi_turn_miss_func_17`의 C 트랙.
- 기존 유효 점수, B 트랙 예산 제한, IFEval 생성 시간 제한, 빈 응답, Django 컨텍스트 제한, 미지원 환경, 진단 항목은 제외한다.
- GPT-OSS 20B MXFP4, context 131072, input 110592, generation 16384, High, 동시성 1, Q8 KV, Flash Attention, 압축 off 유지.
- 항목별 40 모델 호출 / 64 도구 호출 / 600초 / 총 생성 131072토큰 유지. temperature 1 / top_p 1 / seed 123 등 기존 요청 설정 유지.
- 설정 파일에서 바뀐 키는 출처 기록용 `iris_code_version` 하나다. 공식 리더보드 준비 여부는 여전히 false이다.
- 예산 제한에 다시 도달하면 미채점 상태로 기록한다. 공식 평가에서 나온 0점은 MODEL_FAIL, 평가 완료 전 오류는 측정 장애로 구분한다. 미채점을 임의의 0점으로 바꾸지 않는다.

원본 결과 211개 파일의 SHA-256을 수정 전 확보했다. 재측정 종료 후 다시 대조한다. 고정된 범위와 전체 해시는 `measurement-contract.json`, 동일 설정은 `profile.json`과 새 실행 manifest에서 확인할 수 있다.
