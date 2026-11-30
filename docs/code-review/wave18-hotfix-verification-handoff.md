# Wave 1.8 Hotfix — Verification Handoff (to Stage 07)

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-VHAND-2026-11-30 |
| 작성일 | 2026-11-30 |
| From | Stage 06 implementation session |
| To | Stage 07 Independent Recertification |
| Impl status | **HOTFIX PARTIAL** |
| GO authority | **07 only** |

## 1. 무엇을 재인증해야 하는가

| Area | Claim from 01–06 | Must re-prove in 07 |
|---|---|---|
| Pytest suite | 1431 passed / 3 skipped on dirty HEAD | Same suite on frozen fingerprint; no native abort mid-run |
| GUI Mixed | 2/2 PASS after compact identity gate | Independent GUI Mixed ×N without timeout-only |
| Host evidence Todo/Skill | Live PASS in 04 | Spot re-run |
| Context honesty | usable budget 4096 | Spot `/api/ps` + UI |
| Lifecycle exit | product-close 10/10; live Memory exit OK | Routine/Delegate live exit ×10 still open |
| No :8642 product path | guards PASS | Re-run product guards |
| Clean OS / Setup | BLOCKED | VM or honest BLOCKED judgment |
| FPR-13 L5 approval | process_approval_gui FAIL AV | Root-cause or remaining FAIL |

## 2. Fingerprint & HEAD

| Item | Value |
|---|---|
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| Fingerprint | `.tmp/wave18-hotfix/06/source-fingerprint.json` |
| Dirty | Yes — hotfix sources + docs (see fingerprint dirty_file_list) |
| `legacy_migration_approved` | Unchanged |

## 3. Commands (rerun from repo root)

```powershell
.venv\Scripts\python.exe -m pytest -q tests --tb=line
.venv\Scripts\python.exe -m iris.system._check_fpr13_runner --contracts-only --out-dir .tmp/wave18-hotfix-verification/fpr13
.venv\Scripts\python.exe -m scripts.validate_wave17 native --out .tmp/wave18-hotfix-verification/native --attempts 2
.venv\Scripts\python.exe -m scripts.validate_wave17 mcp --out .tmp/wave18-hotfix-verification/mcp --attempts 2
.venv\Scripts\python.exe -m scripts.validate_wave17 mixed --out .tmp/wave18-hotfix-verification/mixed --attempts 2
.venv\Scripts\python.exe -m scripts.validate_wave17 gui-chat --product-tools --mixed-only --out .tmp/wave18-hotfix-verification/gui-mixed
.venv\Scripts\python.exe -m iris.system._check_product_no_gateway_spawn
.venv\Scripts\python.exe -m iris.system._check_owned_lifecycle
```

Evidence for 07 must land under `.tmp/wave18-hotfix-verification/` (not overwrite 01–06).

## 4. Open for 07 judgment

- D-W18-CLEAN-OS BLOCKED
- D-W18-ROUTINE-TEARDOWN-AV / D-W18-DELEGATE-LIVE live×10
- FPR process_approval_gui `0xC0000005`
- Cloud C/F
- Parity live rate still low (Stage 05); classification ≠ live parity
- Optional: Start-Process post-summary `0xC0000005` vs pytest EC 0

## 5. Forbidden for 07

- Accepting Stage 06 self-report as GO
- Weakening Host Evidence / approvals
- Auto model swap for C/F
- Changing `legacy_migration_approved` without user approval
