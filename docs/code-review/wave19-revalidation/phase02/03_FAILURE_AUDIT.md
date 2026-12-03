# Phase 02 — 실패 및 미채점 감사

공식 채점 성공 94건, 정상 채점된 모델 실패 74건이다. 비채점 진단 6건은 성공률 분모에서 제외했다. 미채점 26건은 점수를 null로 보존했다. `INVALID`에는 비채점 진단과 공식 점수가 없는 모델 출력/예산/컨텍스트 종료가 함께 있으므로 원인 필드를 함께 읽어야 한다.

| 분류 | 건수 |
| --- | --- |
| ENV_FAIL | 12 |
| EVALUATOR_FAIL | 2 |
| INVALID | 16 |
| MODEL_FAIL | 74 |
| PASS | 94 |
| TIMEOUT | 2 |

## 미채점 문항

| 벤치마크 | 경로 | ID | 분류 | 원본 원인 | 오류 요약 | 근거 |
| --- | --- | --- | --- | --- | --- | --- |
| ifeval | C | 2275 | TIMEOUT | TIMEOUT | task time budget exceeded | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/2f08dddbaee23b76496041566e1ab50cd01d2908ee872e34016dc1d62ca4e865.json) |
| bfcl | B | memory_kv_52-healthcare-22 | INVALID | BUDGET_EXCEEDED | model call or generation budget exceeded | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/6d7c5e0956819e1a6ce7d90fb3ceda8c5c0779ab2a28f68cdcff80564490c417.json) |
| bfcl | C | memory_kv_52-healthcare-22 | INVALID | BUDGET_EXCEEDED | model call or generation budget exceeded | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/46b8688b6bc1ca8f0781dfb8c70545fefe8db16f980bfdf5fb8a659149cbb257.json) |
| bfcl | B | memory_rec_sum_11-customer-11 | INVALID | BUDGET_EXCEEDED | model call or generation budget exceeded | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/9ccd6e90acf27b93e2d3d5eaefe3ee5d80a41a6a6ca082ed62b461f0f51381c4.json) |
| bfcl | C | memory_rec_sum_11-customer-11 | TIMEOUT | TIMEOUT | IRIS task time budget exceeded while waiting for native response | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/fe113717042915d294bd4cb4a13c8d3fc9ea0d20880ecbdf3c351455c1f39b21.json) |
| bfcl | B | memory_vector_3-customer-3 | ENV_FAIL | ENVIRONMENT | Official web service or vector encoder is unavailable inside the local-only boundary | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/da78562ed189d1f9bf0f9e6f6fc15f92c247e8501c0d91f628e91e6ec9a4bfae.json) |
| bfcl | C | memory_vector_3-customer-3 | ENV_FAIL | ENVIRONMENT | Official web service or vector encoder is unavailable inside the local-only boundary | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/36cf4c1ae107eea1429b38214f39fb5f6ef957575f6a2a84b3769c169768ccc6.json) |
| bfcl | C | multi_turn_long_context_43 | EVALUATOR_FAIL | EVALUATOR | 공식 결과 출력: set JSON 직렬화 실패 | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/bd6ba10c54cb6537aa5103f965322f93b1c564ca0047a0fc7b637ed999cbde81.json) |
| bfcl | B | web_search_base_26 | ENV_FAIL | ENVIRONMENT | Official web service or vector encoder is unavailable inside the local-only boundary | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/db9f61eda7609b051bed7d03621999ea21093b8035f874779cc4124da69a60bd.json) |
| bfcl | C | web_search_base_26 | ENV_FAIL | ENVIRONMENT | Official web service or vector encoder is unavailable inside the local-only boundary | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/6dbcac4eccf94403124deb962469cf438b067d79d72f5d420d83209c08f76c9a.json) |
| bfcl | B | web_search_no_snippet_86 | ENV_FAIL | ENVIRONMENT | Official web service or vector encoder is unavailable inside the local-only boundary | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/db0f3b5892444153644bde766ac25b87e084c04d39fde41432e3cea9febb0fd8.json) |
| bfcl | C | web_search_no_snippet_86 | ENV_FAIL | ENVIRONMENT | Official web service or vector encoder is unavailable inside the local-only boundary | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/1d992a2bcfaecddb3d04a642d0b6da8cda2f6e3e5ae1af4ddb5d14177373ddc5.json) |
| bfcl | B | memory_kv_153-notetaker-23 | INVALID | BUDGET_EXCEEDED | model call or generation budget exceeded | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/9b4c88952aa68676ef47158b5692a1f3f8e18347077f41faee2ffa58fb4db3ae.json) |
| bfcl | C | memory_kv_153-notetaker-23 | INVALID | BUDGET_EXCEEDED | model call or generation budget exceeded | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/8db463f32cf4cc7d8d81b62a9125afd7b4c6b4ada71c141e9510603b734ca48a.json) |
| bfcl | B | memory_rec_sum_148-notetaker-18 | INVALID | BUDGET_EXCEEDED | model call or generation budget exceeded | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/92665d7a1d04d77183ef8ac99a02168802c5e07ab5874f9976f006998a0c255f.json) |
| bfcl | C | memory_rec_sum_148-notetaker-18 | INVALID | BUDGET_EXCEEDED | model call or generation budget exceeded | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/473c67aed18de311d651b8691399a36a00e8320b6fed6ae0ea89b42741d77bac.json) |
| bfcl | B | memory_vector_40-healthcare-10 | ENV_FAIL | ENVIRONMENT | Official web service or vector encoder is unavailable inside the local-only boundary | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/c683ed97e6d5ef6b2901fe7fe57c8c58114da65e8aa5a05cb4f16bc78080fa91.json) |
| bfcl | C | memory_vector_40-healthcare-10 | ENV_FAIL | ENVIRONMENT | Official web service or vector encoder is unavailable inside the local-only boundary | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/3b8529ec13789ccce8650b8c9b6494b666939b9b83a27c578124917f9ef61a30.json) |
| bfcl | C | multi_turn_miss_func_17 | EVALUATOR_FAIL | EVALUATOR | 공식 결과 출력: set JSON 직렬화 실패 | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/6393a2705cc600c20ade647ec0dc23b466278c51609cb460e9c212f3ef773ccb.json) |
| bfcl | B | web_search_base_7 | ENV_FAIL | ENVIRONMENT | Official web service or vector encoder is unavailable inside the local-only boundary | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/7a85b780d6f161b81cf8fe391966744bd23aef2ee7e2f4513f2537ec00591e19.json) |
| bfcl | C | web_search_base_7 | ENV_FAIL | ENVIRONMENT | Official web service or vector encoder is unavailable inside the local-only boundary | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/430d8e2901cb753475a57b6fab59f99774add1a0fa0939a8b33916a460b978cc.json) |
| bfcl | B | web_search_no_snippet_48 | ENV_FAIL | ENVIRONMENT | Official web service or vector encoder is unavailable inside the local-only boundary | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/f27d42f98ea1b1daa5aea3eafd054d8defca69149ed51b7bb21ac2c2c6080b14.json) |
| bfcl | C | web_search_no_snippet_48 | ENV_FAIL | ENVIRONMENT | Official web service or vector encoder is unavailable inside the local-only boundary | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/2f29ed0861859c60f898b3736b5bb6274244436adf79c846a645a912869bd4a5.json) |
| tau2 | B | airline:14 | INVALID | MODEL | model output empty; official simulator requires content or tool calls | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/d1d50a8fb448bde3e8595ddf3500405c09b0d19e73e0cf4cc045d4295197121f.json) |
| tau2 | C | telecom:[service_issue]break_apn_settings\|lock_sim_card_pin[PERSONA:None] | INVALID | MODEL | model output empty; official simulator requires content or tool calls | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/ca291fabee0759c2e079ea8a39961ceef3ecfeb0f3356b066df0a635af5c4d18.json) |
| swebench | B | django__django-15629 | INVALID | CONTEXT | context window exceeded before Provider call | [원본](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/items/ef4e8dbdcc9e00eda9dee785123ff642b4c56dce4498a227268a6812ab8da016.json) |

## 원인별 판단

- 환경 미지원: 원본 web_search 및 memory_vector 시나리오를 유지했다. 외부 서비스/미설치 encoder 조건으로 차단된 것이며 모델의 0점이 아니다.
- 빈 응답: τ² 에이전트가 내용과 도구 호출 모두 없는 응답을 반환해 simulator가 중단됐다. 모델 출력에 원인이 있지만 공식 reward가 없어 MODEL_FAIL 0점으로 집계하지 않는다.
- 호출 한도: 메모리 시나리오가 고정40회 한도에 도달했다. C의 일부는 로컬 budget 오류가 HTTP500으로 전달돼 Core 재시도 대기가 발생했다. 이는 실제 Ollama 장애나 추가 모델 호출이 아니며, 최종 TIMEOUT/BUDGET_EXCEEDED와 원인을 각각 남겼다.
- IFEval2275 C: 16384토큰 length 종료2회 후 다음 요청이 남은 시간에 종료돼300초 TIMEOUT. 확인된 생성 소계32768이며 마지막 요청 usage와 총계는 알 수 없다.
- Django B: 다음 Provider 호출 전에 보수적 입력 추정이110592 예산을 초과했다. 마지막 실제 관측 입력92248이며 다음 요청의 실제 토큰 수는 측정되지 않았다. 관측된 Ollama context overflow라고 주장하지 않는다. 공식 패치 채점은 실행되지 않았다.
- BFCL 일부 C 문항: 평가 adapter가 반환한 결과의 set 자료형을 최종 JSON으로 직렬화하지 못했다. 최종 공식 점수 객체가 남지 않아 미채점으로 유지했다. 위 표에 해당 문항을 모두 열거했다. 예를 들어 장문 C의 호출24건 입력76743/생성10129 관측 소계는 별도 보존했다.

## 유효한 모델 실패 근거

SWE의 공식 채점9건은 모두 resolved=false이며 제출 patch는 모두0바이트다. 저장한 diff와 prediction의 patch 일치를 검사했다. Astropy·Seaborn의 추가 pytest 오류는 공식 채점 대상 밖에도 존재하지만, 대상 FAIL_TO_PASS가 실제 assertion에 실패하고 모든 공식 PASS_TO_PASS가 통과한 것을 확인했다. 이를 평가 실행 장애로 바꾸거나 모델 패치를 대신 수정하지 않았다.

τ² 유효28건의 최종 환경 상태를 공식 `Environment.set_state`로 재생·대조해 각 workspace의 `official-final-state.json`에 저장했다. 마지막 telecom MMS Easy B는 max_steps에서 끝나 마지막 get_data_usage 요청이 실행되지 않았다. 원본101개 메시지를 유지하고, 실행 완료100개 메시지만 상태 재생에 사용했다는 사실과 제외한 요청을 별도 기록했다. reward0은 바꾸지 않았다.

## 집계 보정과 원본 보존

관측 스크립트의 일반 SYSTEM fallback이 명시적 ENVIRONMENT를 덮어쓰던 부분만 수정했다. 실패 재현 후 ENV_FAIL 분류 검사를 통과했다. 평가 결과 유실 시 원본의 임시0 호출 수를 확정값으로 취급하지 않도록 총계는 null, 남아 있는 호출 로그의 관측 소계는 별도 기록했다. 실행 소스·설정·원본 결과를 수정하거나 모델을 재실행하지 않았다. 이전 중간 progress 스냅샷은 역사 기록으로 남기고 최종 normalized 결과를 정본으로 사용한다.

상세 근거: [observed-caveats.json](../../../../.tmp/iris-benchmark/revalidation-phase02/observed-caveats.json), [progress-observations.jsonl](../../../../.tmp/iris-benchmark/revalidation-phase02/progress-observations.jsonl), [tau-state-export-green.log](../../../../.tmp/iris-benchmark/revalidation-phase02/tau-state-export-green.log).
