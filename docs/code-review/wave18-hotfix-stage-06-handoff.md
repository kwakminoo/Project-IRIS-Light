# Wave 1.8 Hotfix — Stage 06 Handoff

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-S06-HANDOFF |
| 작성일 | 2026-11-30 |
| Goal | HF Product Regression & Implementation Handoff only |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| Stage result | **HOTFIX PARTIAL** |
| Next | Stage **07** only after user starts. Do **not** auto-start |

## 1. 결론

제품 회귀 스위트와 필수 L2/L4 검증을 돌렸고, GUI Mixed와 pytest 중반 Qt abort를 최소 수정으로 닫았다. first-party pytest **1431 passed / 3 skipped** (최종 `.tmp/wave18-hotfix/06/pytest-abort/full-suite-final.out`). Clean OS·일부 GUI 승인·Routine/Delegate live exit×10·Cloud C/F는 미완이다. **READY FOR INDEPENDENT RE-CERTIFICATION이 아니라 HOTFIX PARTIAL.** Wave 2 GO 금지.

## 2. What changed (Stage 06)

| Path | Change |
|---|---|
| `iris/engine/_sidecar_main.py` | compact apply on list identity (GUI Mixed) |
| `tests/test_wave17_adaptive_context.py` | regression for compact apply |
| `iris/ui/window/main_window.py` | test_mode skip `app.quit`; closeEvent `drain_delete_later(..., deferred=False)` |
| `iris/ui/window/lifecycle_close.py` | DeferredDelete 펌프 + `finish_test_mode_window` 헬퍼 |
| `tests/test_attachment_pipeline.py` | instance=None 제거; finally는 mid-suite destroy 대신 surfaces keepalive |
| `tests/test_wave18_product_lifecycle.py` | destroy helper 계약 |
| `tests/conftest.py` | WebEngine ready 후 공유 QApplication만 |
| Reports | implementation-report, verification-handoff, this handoff |
| Evidence | `.tmp/wave18-hotfix/06/` |

## 3. Fixed conditions for Stage 07

| Condition | Value |
|---|---|
| Impl status word | **HOTFIX PARTIAL** |
| GUI Mixed | PASS (2/2 measured under `.tmp/wave18-hotfix/06/gui-mixed/`) |
| Pytest first-party | 1431P / 3S (`pytest-abort/full-suite-final.out`) |
| CLEAN-OS | BLOCKED (no VM; Setup.exe missing) |
| Cloud C/F | unchanged BLOCKED / pending approval |
| `:8642` product default | still not required |
| `legacy_migration_approved` | unchanged |

## 4. Verification (measured)

| Check | Result |
|---|---|
| `pytest -q tests` | **1431 passed, 3 skipped** — `pytest-abort/full-suite-final.out` |
| FPR13 contracts-only | 17 PASS / 8 UNVERIFIED |
| FPR13 `--include-live` | 21 PASS / 4 UNVERIFIED |
| FPR13 `--include-gui` | wiki_browser_gui PASS; **process_approval_gui FAIL** `0xC0000005` |
| validate native/mcp/mixed ×2 | EXIT 0 |
| validate gateway-mcp / gateway-restart | EXIT 0 |
| L2 foundation/owned/guards/landing/lifecycle_close | EXIT 0 |
| GUI Mixed product-tools | **2/2 PASS** |
| Owned lifecycle install/update/rollback | EXIT 0 |
| ide_product_control / installer_lifecycle | UNVERIFIED (need product-home / --include-lifecycle) |

Source fingerprint: `.tmp/wave18-hotfix/06/source-fingerprint.json`

## 5. P0 / P1 / P2 for Stage 07

| Priority | Item | Owner |
|---|---|---|
| P0 | Independent recert of Track A claims on frozen fingerprint | **07** |
| P1 | process_approval_gui AV; Routine/Delegate live exit×10 | 07 (return to 02 if product) |
| P1 | ide_product_control + installer_lifecycle when env ready | 07 |
| P2 | Cloud C/F; parity live expansion | user + 07 |
| BLOCKED | Clean Windows VM / Setup.exe | 07 judgment |

## 6. Open / BLOCKED

- D-W18-GUI-TOOLS-MIXED → **PASS** (closed in 06)
- D-W18-CLEAN-OS → **BLOCKED**
- D-W18-ROUTINE-TEARDOWN-AV / D-W18-DELEGATE-LIVE → **PARTIAL**
- FPR L5 process_approval_gui → FAIL residual
- Overall Hotfix **HOTFIX PARTIAL** — not READY / not GO

## 7. Stage 07 entry package

1. `docs/prompts/wave18-hotfix/00_MASTER_Common_Contract.md`
2. `docs/code-review/wave18-hotfix-execution-plan.md`
3. `docs/code-review/wave18-hotfix-verification-contract.md`
4. **This handoff** + `wave18-hotfix-implementation-report.md` + `wave18-hotfix-verification-handoff.md`
5. Tracker + RCA + prior stage handoffs 01–05
6. Prompt: `docs/prompts/wave18-hotfix/07_RV_Independent_Recertification.md`
7. Evidence: `.tmp/wave18-hotfix/06/` (+ 01–05); 07 writes `.tmp/wave18-hotfix-verification/`

## 8. Forbidden

- Wave 2 / PRODUCTION GO in this session
- Auto-start stage 07
- Commit/push unless user asks
- Changing `legacy_migration_approved`
- Calling HOTFIX PARTIAL a full READY without fixing open BLOCKED/FAIL items (07 decides)

## 9. Implementation status word

**HOTFIX PARTIAL**
