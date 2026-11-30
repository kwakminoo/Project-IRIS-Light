# Wave 1.8 Hotfix — Model Comparison

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-MODEL-CMP |
| 작성일 | 2026-11-30 |
| 상태 | Stage **04** L Todo/Skill/Headless-Mixed measured; GUI Mixed residual; C/F still blocked |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |

## 1. 결론

Stage 01은 Control/L/C/F 접근 상태를 고정했다. Stage 03은 Local L의 **matched-context** 기준을 실측했다. Advertised 131072 ≠ usable 4096. `/v1` `options.num_ctx`는 실효 창을 바꾸지 않는다. 전체 대조 실험은 04/06. C는 카탈로그 부재로 자동 대체 금지·BLOCKED. F 라이브 호출은 사용자 승인 전 보류.

## 2. Fixed cohorts (Master M3)

| Label | Identity | Preflight (01) |
|---|---|---|
| Control | Deterministic Provider fixture at **model response boundary only** | READY — real Engine/GUI/Policy/Dispatcher path required in later stages |
| L | Ollama `gpt-oss:20b` | READY — listed in `ollama list` |
| C | NVIDIA `openai/gpt-oss-20b` | **BLOCKED** — absent from GET `/models` (30 models). No swap to another id |
| F | NVIDIA `nvidia/nemotron-3-ultra-550b-a55b` | Catalog **present**; live chat/stream/tool = **pending user approval** (quota/paid unclear) |

NVIDIA base: `https://integrate.api.nvidia.com/v1` via IRIS Credential Store (key masked only).  
Evidence: `.tmp/wave18-hotfix/01/nvidia-models-preflight.json`, `model-cohort-status.json`.

## 3. Experiment plan (frozen before live C/F)

| Dimension | Plan |
|---|---|
| Data | Synthetic files/docs/accounts/markers only; no real Memory/Wiki/history/PII to cloud |
| Catalog / grants | Same tool catalog, permission, initial state, success criteria per cohort |
| Markers | Unique per attempt; expected answers never exposed to the model |
| Matched-context vs native-capability | Recorded separately |
| Sample targets | Native/MCP/Mixed/Shell ×10 per available model; Todo/Clarify/Delegate ×5; Memory/Skill samples; Routine included |
| Interrupt | Rate-limit → pause & record; no silent sample shrink after failures |
| tool_choice | Forced only for diagnosis; scoring uses auto / normal |

Budget from execution plan remains. If C stays unavailable, report denominator without substituting models.

## 4. Fixture reuse

Investigate/reuse existing `validate_wave17` and Provider fixtures for Control Track A. Deterministic responses inject only at provider boundary.

## 5. Open approvals for user

1. Confirm whether NVIDIA F live chat/stream/tool-call traffic is in free quota / approved paid scope.
2. C unavailable: keep BLOCKED (no alternate model unless user names one and updates contract).

## 6. Stage 03 local context (L only)

| Layer | `gpt-oss:20b` (measured) |
|---|---|
| Advertised (`/api/show`) | 131072 |
| User configured / requested wish | 64000 (config wish; not applied on `/v1`) |
| Effective loaded (`/api/ps` after `/v1` turns) | 4096 |
| Safe usable budget | 4096 (`conservative_default`; no Modelfile `num_ctx`) |
| `/v1` options none / 8192 / 64000 | ps snapshot stayed 4096 for all three |
| Native-capability | tools+thinking advertised on show; separate from matched-context |

Evidence: `.tmp/wave18-hotfix/03/ollama-v1-context-probe.json`, `source-fingerprint.json` `live_layers`.

Matched-context vs native-capability remain separate for 04/06 scoring.

## 7. Stage 04 Local L (auto tool_choice)

| Task | Control / Track A | Live L (`gpt-oss:20b`) | Notes |
|---|---|---|---|
| Todo host proof | PASS (pytest + self-checks) | **3/3 PASS** | Prior fail mode was compact hiding `get_state` |
| Skill lifecycle reuse | PASS (host_evidence + product) | **PASS** | List description no longer leaks body markers |
| Mixed tools | Headless **2/2 PASS** | GUI mixed **PARTIAL** | No timeout-only patch; residual stall |
| Clarify / Delegate functional | pytest **21 PASS** | not re-run ×5 live | Exit×10 still 02 residual |
| Cloud C/F | — | **BLOCKED** / pending | No auto-swap |

Evidence: `.tmp/wave18-hotfix/04/` (todo-live logs, skill-lifecycle-pass.json, headless-mixed, gui-mixed-only*).

## 8. History

| Date | Change |
|---|---|
| 2026-11-30 | Draft created in stage 01; no full comparison runs |
| 2026-11-30 | Stage 03: L context layers + `/api/ps` probe recorded; C/F unchanged |
| 2026-11-30 | Stage 04: Todo/Skill/Headless-Mixed L results; GUI Mixed residual |
