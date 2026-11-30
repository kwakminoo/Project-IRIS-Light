# Wave 1.8 Hotfix — Stage 04 Handoff

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-S04-HANDOFF |
| 작성일 | 2026-11-30 |
| Goal | Agent Reliability only |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| Stage result | **PARTIAL** |
| Next | Stage **05** only. Do **not** auto-start |

## 1. 결론

Todo host proof와 Skill reuse 제품 결함을 닫았다. Live L Todo 3/3, Skill lifecycle PASS. Headless Mixed PASS. GUI Mixed는 간헐 stall/착지 실패로 PARTIAL. 전체 Hotfix는 아직 in progress. 최종 GO는 07만.

## 2. What changed

| Path | Change |
|---|---|
| `iris/engine/tool_surface.py` | compact `get_state` ambient + exact tool token pin |
| `iris/engine/runtime.py` | skill.view completion gate + host text capture |
| `iris/ui/control_actions/learning.py` | skill.view resource → SKILL.md normalize |
| `iris/ui/chat/skill_mcp_dialogs.py` | list description does not embed body markers |
| Tests | `test_wave18_tool_surface_compact.py` + skill/host_evidence updates |
| Docs | agent-reliability-report, model-comparison, tracker, RCA, this handoff |
| Evidence | `.tmp/wave18-hotfix/04/` |

## 3. Fixed conditions for Stage 05

| Condition | Value |
|---|---|
| Local L | `gpt-oss:20b`, usable budget **4096** (stage 03) |
| Control Track A | provider-boundary fixtures only |
| Cloud C | BLOCKED (not in NVIDIA catalog) |
| Cloud F | BLOCKED_PENDING_USER_APPROVAL |
| Todo host mint | requires real host success; tokens not weakened |
| Skill reuse | require host `skill.view` for explicit view goals; list metadata ≠ body |

## 4. Verification (measured)

| Check | Result |
|---|---|
| pytest compact+skill+host+todo | **32 passed** |
| pytest clarify+delegate | **21 passed** |
| `_check_tool_surface`, todo host self-checks | **ok** |
| Live todo_live ×3 | **3/3 PASS** |
| Live skill_lifecycle | **PASS** (after description fix) |
| Headless mixed ×2 | **2/2 PASS** |
| GUI mixed-only | **PARTIAL** (grounded fail; 180s timeout residual) |

Source fingerprint: `.tmp/wave18-hotfix/04/source-fingerprint.json`

## 5. P0 / P1 / P2 for next stages

| Priority | Item | Owner |
|---|---|---|
| P0 | Hermes parity re-aggregate / Kanban symbol | **05** |
| P1 | GUI Mixed stall root (timestamps); full product-tools ×N | 06 |
| P1 | Delegate/Routine live exit ×10 residual | 02 / 06 |
| P2 | Cloud C/F | user + 06/07 |
| BLOCKED | Clean Windows VM | 06/07 |

## 6. Open / BLOCKED

- D-W18-TODO-HOST-PROOF → **PASS**
- D-W18-SKILL-REUSE → **PASS**
- D-W18-GUI-TOOLS-MIXED → **PARTIAL**
- D-W18-DELEGATE-LIVE → functional regression OK; exit live UNVERIFIED
- Cloud C/F → unchanged BLOCKED / pending

## 7. Stage 05 entry package

1. `docs/prompts/wave18-hotfix/00_MASTER_Common_Contract.md`
2. `docs/code-review/wave18-hotfix-execution-plan.md`
3. `docs/code-review/wave18-hotfix-verification-contract.md`
4. **This handoff** + tracker + RCA + agent-reliability-report + model-comparison
5. Prompt: `docs/prompts/wave18-hotfix/05_HF_Hermes_Parity.md`
6. Keep matched-context 4096 for any L comparisons

## 8. Forbidden

- Wave 2 / PRODUCTION GO
- Auto-start stage 05 in this session
- Commit/push unless user asks
- Mixed timeout-only patches
- Weakening host evidence tokens

## 9. Implementation status word (stage only)

Stage 04 deliverables: **PARTIAL**. Overall Hotfix **in progress**. Final GO only in stage 07.
Overall handoff word for later 06: not yet `READY FOR INDEPENDENT RE-CERTIFICATION` (Mixed/GUI residual).
