# Wave 1.8 Hotfix 3 Final Patch — Phase 03 entry gate

2026-12-02 KST. **판정: BLOCKED.** 현재 PC에서 선택된 32,768 컨텍스트의 GPT-OSS 20B가 CUDA 워밍업을 통과하지 못했다. 따라서 Wave 1.9의 신뢰할 수 있는 B/C 평가 환경을 현재 상태로 구축할 수 없다. 공식 평가 어댑터의 부재 자체는 구현 착수 차단 사유가 아니다. 정식 벤치마크와 Wave 1.9 구현은 시작하지 않았다.

## 범위, 코드, 버전

Phase 01의 [런타임·토큰 보고서](final-patch-phase01-runtime-token.md), Phase 02의 [압축·평가 계약 보고서](final-patch-phase02-context-benchmark.md), [Phase 02 실행 프로필](benchmark-profile-phase02-contract.json)을 검토했다. 이 단계에서 확인된 **SYSTEM 결함**은 불완전한 샘플링 증거와 공식 어댑터 부재 때문에 격리된 합성 관측까지 `assert_profile_ready()`가 차단하던 점이다. `iris/runtime/benchmark_profile.py`에 관측용 필수 경계 검사를 분리하고 `isolated_turn()`에서 사용했다. `iris/engine/_sidecar_main.py`도 같은 검사를 사용한다. `run_budget_source=planned_adapter_limits`인 관측은 허용하되, `enforced_adapter`인 정식 실행은 기존의 샘플링·어댑터 준비 검사로 계속 차단한다. 회귀 검사는 `tests/test_wave18_hotfix3_final_patch_phase03.py`에 있다. Phase 01·02의 다른 변경은 이 단계에서 수정하지 않았다.

보고서 작성 시 코드 식별자: `9de1f6fbef2154273179a048c6245cdd597048e3+diff:857d9e47da0b300ff6ac4f7be27db9e69bc890779b9118334027c0b9cbb7e2d0`. 이는 `_code_version()`이 `iris`와 `vendor/iris-agent-core`를 해시한 값이다. 보고서·테스트 파일은 해시 대상 밖이므로 보고서 작성만으로 값이 바뀌지 않는다. 작업 트리는 Phase 01·02의 미커밋 변경을 포함한다. Phase 02 프로필 SHA-256: `1AF17F20E0F0429C6CA61D7F0EAD19ACCB2527F4A34DC026D3AE5D945B718BFF`. 이 프로필은 **과거 32,768 할당 관측 계약**이며 현재 실행 가능 상태의 인증서가 아니다.

## F01 — Runtime & Context Validation: 실패 / ENVIRONMENT·PROVIDER

| 항목 | 실제 증거와 현재 상태 |
| --- | --- |
| 서버·모델 | Ollama `0.40.15`; `gpt-oss:20b`, digest `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe`, GGUF MXFP4. |
| Parallel | 사용자 환경 `OLLAMA_NUM_PARALLEL=1`; 실행 서버 로그도 `1`, runner `n_seq_max=1`. 별도 진단 서버에도 `1` 적용. |
| 컨텍스트 | 사용자 환경과 서버 설정 `32,768`. 로드 시도 runner `n_ctx=32,768`. 이번 검증의 **현재 `/api/ps`는 빈 목록**이므로 실제 할당은 없음; IRIS 평가 유효 컨텍스트도 확정할 수 없다. 시작 시점에는 다른 요청이 로드한 `64,000` 할당이 있었으며 Phase 01 프로필과 불일치했다. 그 모델은 자연 만료됐다. |
| 출력·입력 | 계획된 호출당 생성 상한 `16,384`, 안전 여유 `1,024`, 도구 스키마 전 입력 상한 `15,360`. 일반 채팅은 32,768 할당 시 생성 상한 `8,192`. 장문 합성 입력은 30,943자, SHA-256 `8920a9059b2b40fcd714a9b9d855ece1a97888ac25c3f90542475e5d27493ba6`; 실제 tokenizer 입력 토큰은 Provider가 응답하지 않아 **알 수 없음**. 따라서 실제 입력 + 생성 예약이 32,768 안에 들었다고 판정할 수 없다. |
| High·생성 | 장문 `/v1/chat/completions` 요청은 `reasoning_effort=high`, `max_tokens=16,384`, `stream=false`. 요청은 모델 워밍업에서 HTTP 500으로 끝났다. 실제 생성 토큰, `finish_reason`, 응답 속도는 관측되지 않았다. |
| GPU·KV | RTX 5070 Ti, 총 16,303 MiB; 실패 후 유휴 상태 1,161 MiB 사용 / 14,835 MiB 여유. 로드 로그에는 25/25 GPU 레이어, F16 KV 768 MiB + SWA 18 MiB, GPU compute 122.77 MiB, CPU runner 8 threads가 기록됐다. 안정적인 로드 후 VRAM 점유나 CPU/GPU 추론 배분은 이번에 관측되지 않았다. OOM 메시지는 없고 CUDA `MUL_MAT failed` / `shared object initialization failed`가 빈 워밍업에서 발생했다. |

대표 장문 요청 1회는 모델 로드에서 실패했다. 같은 메인 서버에서 짧은 High 진단 요청 1회도 같은 HTTP 500이었다. 기존 서버 종료·재시작 명령은 자동 승인 검토가 `blocked by policy`로 거부했다. 기존 프로세스를 유지한 채 포트 `11435`에 Parallel=1/32,768 별도 Ollama를 실행하고 짧은 High 요청 1회를 보냈으나 동일한 빈 워밍업 CUDA 오류를 재현했다. 진단 서버는 종료했다. 이는 장문 이해 능력이나 답변 품질의 증거가 아니며, 환경·백엔드 원인은 더 좁혀지지 않았다. Phase 01의 짧은 32,768 성공은 과거의 유효한 관측으로 남지만 현재 재현되지 않는다.

## F02 — Native Agent Execution: 미완료 / ENVIRONMENT

이번 단계의 실제 IRIS 사용자 턴과 성공한 Provider 호출은 **0회**다. 모델이 로드되지 않아 격리 작업 공간의 다단계 파일 읽기·수정·검증 작업을 시작하지 않았다. 따라서 네이티브 도구 호출, 도구 결과의 후속 추론, 실제 작업 결과, 호출별 종료 원인·생성량, 허위 완료 방지, 이전 1,024 토큰 상한 문제의 해결을 **실제 모델로 확인하지 못했다**. Phase 02의 활성 Core `READY` 턴은 High 단일 호출(입력 1,062 / 생성 51 / `stop`)의 기본 경로 증거일 뿐 다단계 작업 증거는 아니다. 코드의 일반 8,192/평가 16,384 생성 예산과 호출별 기록 경로는 집중 회귀로 검증됐으나 장문 안정성 주장은 하지 않는다.

## F03 — Context Preservation & Retrieval: 계약 통과, 실제 응답 경로 제한 / CONTEXT

중간의 `billing.csv` 수정·공유 금지 제약, 원문 메시지 ID와 `model_content`, 도구 결과·실행 ID가 압축 후 참조에 남고 원본 History가 불변인 집중 검사를 통과했다. 예산 내에서 원문을 보존하며 입력량을 줄일 수 없으면 압축은 실패하고 상태를 수정하지 않는다. 채팅 전환, 평가 세션 분리, 선택 채팅의 원형 게이지와 표시된 생성 예약을 쓰는 상세 입력 예산도 회귀 검사를 통과했다. 이는 결정론적 계약이다. 실제 앱의 라이브 호버·채팅 전환 동작과 실제 모델의 압축 후 지시 준수는 이번에 관측되지 않았다.

`chat.search_past`의 출처 표시와 임베딩 경로는 모의 검색 결과를 통한 집중 검사로 확인했다. 새 채팅의 실제 검색·모델 응답은 수행하지 않았다. 현재 검색 도구는 의미 검색을 요구하고, 임베딩 모델을 금지한 이번 범위에서 임베딩이 없으면 빈 결과와 명시적 안내를 반환한다. 이 제한을 실제 검색 성공으로 바꾸어 기록하지 않는다.

## F04 — Benchmark Parity & Isolation: 계약 통과, 실제 B/C 실패 / PROVIDER·ENVIRONMENT

Phase 02의 공통 프로필은 동일 digest/Ollama 0.40.15/MXFP4, High, Parallel=1, F16 KV, 32,768, 호출당 16,384, 최대 8회·총 생성 131,072·120초 계획, 압축 off, 도구 0개다. B/C 모두 temperature `1.0`, top-p `1.0`을 의도하지만 백엔드 적용은 미확인이고 seed는 `null`; `/v1` top-k는 지원 증거가 없다. 관측용 요청은 미확인 샘플링 필드를 명시하지 않도록 구성돼 있으나, 실제 wire 및 백엔드 동등성은 이번에 확인하지 못했다. IRIS의 시스템 프롬프트와 도구·실행 프로토콜은 의도적 비교 변수다. 프로필의 120초 제한은 공식 Runner 없이 계획값이며 채점용 강제가 아니다.

B의 합성 장문 요청 1회는 로드 중 HTTP 500으로 실패했다. C는 같은 할당을 확인할 수 없어 요청하지 않았다. 다른 두 합성 항목의 새 session ID·빈 도구 허용 목록·서로의 문제문 부재·Wiki 학습 제외·이전 기록 차단은 결정론적 검사로 확인했으며 실제 B/C 점수는 **없다**. `assert_profile_ready()`는 샘플링·seed·Runner 증거가 없어 정식 평가를 계속 차단한다. 현재 프로필에는 공식 BFCL V4, Tau2-Bench, IFEval, SWE-Bench Verified 어댑터가 없고, 도구 허용량 0이므로 도구 평가는 지원하지 않는다.

## 검증 수량·분류·인수인계

- Phase 03 실제 사용자 요청: IRIS 0회, 순정 Ollama 3회(장문 1, 짧은 진단 2); HTTP Provider POST 3회, 성공 0회. Phase 01·02의 이전 실측은 각 보고서에 별도 기록돼 있으며 이 수에 합산하지 않았다. 다른 모델·클라우드·vLLM·공식 벤치마크는 호출하지 않았다.
- 코드 전 회귀: 기존 Phase 01/02/03 및 관련 Provider E2E 40 passed. 코드 수정 후 집중 19 passed(Phase 03 새 계약, 기존 Phase 02/03, 중간 제약 보존, 과거 채팅 출처/임베딩 불가 경로). `git diff --check` 통과. 전체 저장소 테스트는 실행하지 않았다. 실제 Core 턴은 CUDA 로드 실패로 실행 불가했다.
- **SYSTEM 수정:** 합성 관측을 정식 평가 준비 검사와 분리했다. **ENVIRONMENT/PROVIDER 미해결:** 선택된 32,768 runner의 CUDA 빈 워밍업 크래시와 HTTP 500. **CONTEXT 제한:** 임베딩 금지 시 실제 과거 채팅 의미 검색 미검증. **TEST 제한:** 메인 서버 재시작 자동 승인 거부; 별도 서버에서 동일 실패 확인. **MODEL:** 판단 결과가 없어 모델 오류로 분류하지 않았다.
- Wave 1.9 인수인계: 먼저 동일 32,768/Parallel=1/F16에서 안정적으로 로드하고 대표 장문 입력의 실제 토큰·종료·속도·VRAM을 확인해야 한다. 그 후 **한 번**의 다단계 High 네이티브 작업으로 1,024 제한 해소와 호출별 기록을 확인하고, 같은 프로필의 B/C 합성 관측을 완료해야 한다. 공식 어댑터/Runner는 문제별 도구 허용·승인 경계, 데이터셋과 채점, 완전한 샘플링·seed 적용 검증, 시간/호출/총 생성/도구 예산 강제, 종료 이유 처리, 세션·기억 격리, 실행 환경 재현 기록을 구현해야 한다. 도구 어댑터가 없다는 사실만으로 구현을 차단하지 않지만, 공식 실행 준비 완료로 표시할 수 없다.
- Wave 3 연기: vLLM 비교·전환, 병렬 슬롯 확대와 병렬 부하/성능 조율. 이번에는 Parallel=1만 다뤘다.

**게이트 재진입 조건:** 현재 CUDA 로드 실패를 환경에서 해결하고 `/api/ps`가 실제 32,768을 보고한 뒤, 위의 최소 F01 장문 1회·F02 다단계 1회·F04 B/C 관측을 완료한다. 그 전에는 신뢰할 수 있는 평가 실행 환경이라고 판정하지 않는다.
