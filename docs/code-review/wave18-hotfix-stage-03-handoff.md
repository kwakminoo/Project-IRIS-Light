# Wave 1.8 Hotfix — Stage 03 Handoff

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-S03-HANDOFF |
| 작성일 | 2026-11-30 |
| Goal | Context & Provider effective honesty only |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| Stage result | **PASS** (local); Cloud C/F still blocked from 01 |
| Next | Stage **04** only — do **not** auto-start |

## 1. 결론

D-W18-CONTEXT-EFFECTIVE의 제품 허위(게이지=advertised)를 닫았다. Live 측정: advertised **131072**, user wish **64000**, `/v1` options 무시, `/api/ps` **4096**, safe budget **4096** (`conservative_default`). `/v1` num_ctx strip 유지. Cloud C/F live 비교는 01 상태를 이어받는다.

구현 위임: [HF-03 context layers](3dccd9e1-62b8-4b8d-a9a0-c6a3585219d1) → [Review](3dccd9e1-62b8-4b8d-a9a0-c6a3585219d1#changes). 메인이 unittest 20 + foundation 2 + live probe/layers를 재실행해 확정.

## 2. What changed

| Path | Change |
|---|---|
| `iris/infrastructure/ollama_client.py` | `ContextWindowLayers`, `context_window_layers`; tuple wrap |
| `iris/ui/window/main_window.py` | `_context_layers_for`; limit = safe_usable_budget |
| `iris/ui/chat/chat_panel.py` | `set_context_usage(..., advertised=)` |
| `iris/ui/widgets/context_ring.py` | Advertised vs usable tooltip |
| `tests/test_wave18_context_effective.py` | red-first contracts |
| Docs | context-provider-report, model-comparison, tracker, RCA, this handoff |
| Evidence | `.tmp/wave18-hotfix/03/` |

## 3. Fixed conditions for Stage 04

| Condition | Value |
|---|---|
| Local model L | `gpt-oss:20b` via Ollama `0.40.15` |
| Matched-context baseline | usable budget **4096** unless Modelfile `num_ctx` present |
| Do not claim | requested/`ollama_num_ctx` 64000 as effective on `/v1` |
| Control Track A | deterministic fixture at provider boundary only |
| Cloud C | BLOCKED (not in NVIDIA catalog) — no auto-swap |
| Cloud F | BLOCKED_PENDING_USER_APPROVAL |
| Gauge contract | UI limit = `safe_usable_budget`; advertised separate |

## 4. Verification (measured)

| Check | Result |
|---|---|
| `unittest` adaptive + context_effective | **20 passed** |
| `pytest` foundation provider | **2 passed** |
| Live `/v1` probe none/8192/64000 → ps | **4096 / 4096 / 4096** |
| Live `context_window_layers(gpt-oss:20b, requested=64000)` | adv 131072, budget 4096, loaded 4096 OBSERVED |

Source fingerprint: `.tmp/wave18-hotfix/03/source-fingerprint.json`

## 5. P0 / P1 / P2 for next stages

| Priority | Item | Owner |
|---|---|---|
| P0 | Todo host proof, Skill reuse, GUI Mixed timeout root, Delegate functional | **04** |
| P1 | Live routine + delegate exit ×10 residual | 02 / 04 / 06 |
| P2 | GUI pass-through of `user_configured`; reserved_output/tool_schema fill | later |
| P2 | Cloud C/F | user + 04/06 |
| BLOCKED | Clean Windows VM | 06/07 |

## 6. Open / BLOCKED

- D-W18-CONTEXT-EFFECTIVE → **PASS** (honesty)
- Provider Cloud C/F live → still BLOCKED / pending approval
- Stage 02 residual live exit matrices unchanged

## 7. Stage 04 entry package

1. `docs/prompts/wave18-hotfix/00_MASTER_Common_Contract.md`
2. `docs/code-review/wave18-hotfix-execution-plan.md`
3. `docs/code-review/wave18-hotfix-verification-contract.md`
4. **This handoff** + tracker + RCA + context-provider-report + model-comparison
5. Prompt: `docs/prompts/wave18-hotfix/04_HF_Agent_Reliability.md`
6. Keep context fixed conditions above for matched-context runs

## 8. Forbidden

- Wave 2 / PRODUCTION GO
- Auto-start stage 04 in this session
- Commit/push unless user asks
- Inject unsupported `num_ctx` on `/v1`
- Force 64000 as usable everywhere

## 9. Implementation status word (stage only)

Stage 03 deliverables: **PASS**. Overall Hotfix **in progress**. Final GO only in stage 07.
