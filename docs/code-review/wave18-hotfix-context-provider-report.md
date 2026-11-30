# Wave 1.8 Hotfix — Context & Provider Report (Stage 03)

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-CTX-03 |
| 작성일 | 2026-11-30 |
| 관련 | D-W18-CONTEXT-EFFECTIVE; Gate 01/15; Master M2 Track A/B/C |
| 대상 | Ollama `/v1` context honesty + Provider cohort status |
| 목적 | Advertised ≠ usable 허위 표시 종결 증거 |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| Stage result | **PASS** (local context honesty); Cloud C/F live **BLOCKED** (carry from 01) |

## 1. 결론

실효 Context 결함의 핵심은 4096 자체가 아니라 **GUI가 advertised(131072)를 usable limit로 쓰던 허위**였다. Engine은 이미 Modelfile/`conservative_default=4096` budget을 썼고 `/v1`에 `num_ctx`를 주입하지 않았다. Stage 03은 `ContextWindowLayers`를 단일 진실로 두고 게이지 limit를 `safe_usable_budget`으로 맞췄다. Live `/api/ps`는 `/v1`에 8192·64000을 넣어도 snapshot **4096**이었다.

## 2. 구조

```
GUI ContextRing
  ← MainWindow._refresh_context_gauge
      ← _context_limit_for → ContextWindowLayers.safe_usable_budget
      ← advertised (tooltip only when ≠ usable)
Engine sidecar CONTEXT_BUDGET
  ← OllamaClient.openai_context_budget (tuple wrap)
      ← context_window_layers (advertised / requested / loaded / budget)
Ollama
  /api/show → advertised, Modelfile parameters
  /v1/chat/completions → options.num_ctx ignored (measured)
  /api/ps → effective_loaded snapshot (not request-correlated claim)
```

이번 요청의 갈림길: **게이지 limit 소스** (advertised → safe_usable_budget).

## 3. 코드 리뷰

| 지점 | 한 일 | 예전 실패 이유 |
|---|---|---|
| `ContextWindowLayers` | 층을 frozen dataclass로 고정 | 숫자 의미가 파일마다 달랐음 |
| `context_window_layers` | budget = Modelfile else 4096; requested 기록만 | `/v1` wish를 usable로 취급 위험 |
| `openai_context_budget` | thin tuple wrapper | 기존 sidecar/테스트 호환 |
| `MainWindow._context_limit_for` | safe_usable_budget | advertised를 limit로 사용 |
| `ContextRingWidget.set_usage` | Advertised vs usable tooltip | 한 숫자만 표시 |
| `_instrument_ollama_context` | **미변경** — `/v1` num_ctx strip 유지 | (회귀 방지) |

하지 않은 일: Wave 2 동적 profile/압축 최적화; 사용자 Modelfile 영구 변경; 전환경 64000 강제; Cloud C/F live 호출; Stage 04 Agent reliability.

## 4. 검증 (measured)

| Track | Check | Result | Evidence |
|---|---|---|---|
| A | unittest adaptive + context_effective | **20 passed** | `.tmp/wave18-hotfix/03/unittest-context.txt` |
| A | pytest foundation provider ollama/openai | **2 passed** | `.tmp/wave18-hotfix/03/pytest-foundation-provider.txt` |
| A | Live layers API (`gpt-oss:20b`, requested 64000) | advertised 131072, budget 4096, loaded 4096 OBSERVED | fingerprint `live_layers` |
| C | Ollama 0.40.15 `/api/show` | no Modelfile `num_ctx`; caps tools+thinking | probe json |
| C | `/v1` options none / 8192 / 64000 → `/api/ps` | **all 4096** | `ollama-v1-context-probe.json` |
| B | Cloud C `openai/gpt-oss-20b` | **BLOCKED** catalog absent | stage 01 preflight |
| B | Cloud F Nemotron | **BLOCKED_PENDING_USER_APPROVAL** | stage 01 |

분류: GUI 허위 → **IMPLEMENTATION_DEFECT** (closed). `/v1`가 num_ctx를 무시하고 runner가 4096인 현상 자체는 **PROVIDER_DEFECT/capability**가 아니라 정직한 budget 정책의 입력. Cloud live는 ENVIRONMENT/승인 경계.

## 5. 개선안 (빈 자리만)

| Gap | Note |
|---|---|
| GUI에 `user_configured` 미전달 | layers API는 받지만 `_context_layers_for`는 model만 조회 — P2 |
| `reserved_output` / tool_schema_budget | 필드만 예약; Wave 2 또는 04 측정 |
| NVIDIA C/F matched-context 비교 | 승인·카탈로그 해소 후 04/06 |
| Headless vs GUI 동일 payload 장문 overflow | 대표 short probe만 03; 장문·Memory/Wiki 혼합은 04/06 회귀 |

## 6. 차용

| 이름 | 가져올 부분 | 이번에 안 가져오는 이유 |
|---|---|---|
| Ollama OpenAI-compat docs | context는 Modelfile/`/api/chat` options | 제품 `/v1`에 undocumented num_ctx 재주입 금지 |
| 기존 W18 budget | conservative 4096 + strip | 유지 |
| 새 압축 엔진 / 외부 ctx lib | — | Wave 2; YAGNI |

## 7. 조치

1. Tracker·RCA·model-comparison·stage-03-handoff 갱신.
2. 다음 세션은 **04 Agent Reliability**만 사용자 시작 시 실행.
3. 최종 GO 금지.
