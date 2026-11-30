# Wave 1.8 Hotfix — Stage 05 Handoff

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-S05-HANDOFF |
| 작성일 | 2026-11-30 |
| Goal | HF Hermes Capability Parity & Legacy Closure only |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| Stage result | **PARTIAL** |
| Next | Stage **06** only after user starts. Do **not** auto-start |

## 1. 결론

CSV 재집계·Kanban 14·T18 심볼·필수 경로 evidence 연결·UNVERIFIED74 버킷을 닫았다. live PASS는 Skill+Todo 5행뿐이다. classification 100% ≠ live parity ≈2.5%. 제품 :8642 비의존·migration flag 미변경. GUI Mixed residual로 전체 Hotfix는 계속 in progress. **READY FOR INDEPENDENT RE-CERTIFICATION 아님.**

## 2. What changed

| Path | Change |
|---|---|
| `docs/code-review/wave18-hermes-parity-matrix.csv` | T18 symbols; evidence links; status PASS×5 PARTIAL↑; disposition unchanged |
| `docs/code-review/wave18-hermes-capability-inventory.md` | Kanban 15→14; TTS authority prose |
| `docs/code-review/wave18-hotfix-parity-report.md` | Stage 05 report |
| Tracker / RCA / execution-plan S05 / independent audit gaps | Updated |
| Evidence | `.tmp/wave18-hotfix/05/` |
| Product code | **none** (docs/CSV/evidence only) |

## 3. Fixed conditions for Stage 06

| Condition | Value |
|---|---|
| Parity matrix | disposition tallies frozen as before; status PASS only where live/unit evidence linked |
| Kanban | 14 core names (T26–T39) |
| T18 authority | `voice.synthesize`, `voice.play`, `voice.tts_status` |
| DEFER-W2/W3 | Explicit; no mass reimplementation |
| `:8642` | Not required on product default path |
| `legacy_migration_approved` | Unchanged |
| Local L | `gpt-oss:20b`, usable budget **4096** (stage 03) |

## 4. Verification (measured)

| Check | Result |
|---|---|
| CSV re-aggregate | before/after JSON under `.tmp/wave18-hotfix/05/` |
| pytest legacy+voice+residual | **21 passed** |
| `_check_product_no_gateway_spawn` | **ok** |
| `_check_speaktools_single_authority` | **ok** |
| `_check_product_no_iris_control_mcp` | **ok** |
| Settings no :8642 default | **True** |
| PIN / SOURCE_MANIFEST | **match** `a382af23…` |

Source fingerprint: `.tmp/wave18-hotfix/05/source-fingerprint.json`

## 5. Key tallies before → after

| Metric | Before | After |
|---|---|---|
| Disposition | KEEP2 … UNVERIFIED74 (unchanged shape) | **same** |
| Status UNVERIFIED | 198 | 184 |
| Status PARTIAL | 4 | 13 |
| Status PASS | 0 | 5 |
| Classification rate | 1.0 | 1.0 |
| Live parity rate | 0.0 | ≈0.0248 |

## 6. P0 / P1 / P2 for Stage 06

| Priority | Item | Owner |
|---|---|---|
| P0 | GUI Mixed stall / product-tools ×N | **06** |
| P1 | Shell/IDE live + FPR-13 incomplete | 06/07 |
| P1 | Delegate/Routine live exit ×10 | 06 |
| P1 | UNVERIFIED needs_investigation (T15–T17, X06–X08, D08) | 06 |
| P2 | Cloud C/F | user + 06/07 |
| BLOCKED | Clean Windows VM | 06/07 |

## 7. Open / BLOCKED

- D-W18-GUI-TOOLS-MIXED → **PARTIAL** (from 04)
- Parity classification complete; live parity incomplete → tracked in RCA parity gap
- Overall Hotfix **in progress**
- Final GO only in stage **07**

## 8. Stage 06 entry package

1. `docs/prompts/wave18-hotfix/00_MASTER_Common_Contract.md`
2. `docs/code-review/wave18-hotfix-execution-plan.md`
3. `docs/code-review/wave18-hotfix-verification-contract.md`
4. **This handoff** + tracker + RCA + `wave18-hotfix-parity-report.md`
5. Prompt: `docs/prompts/wave18-hotfix/06_HF_Product_Regression.md`
6. Evidence: `.tmp/wave18-hotfix/05/` + prior 01–04

## 9. Forbidden

- Wave 2 / PRODUCTION GO
- Auto-start stage 06 in this session
- Commit/push unless user asks
- Changing `legacy_migration_approved`
- Promoting status to PASS without real evidence
- Mass reimplementation of optional/Kanban/image/computer-use

## 10. Implementation status word (stage only)

Stage 05 deliverables: **PARTIAL**. Overall Hotfix **in progress**. Not `READY FOR INDEPENDENT RE-CERTIFICATION`.
