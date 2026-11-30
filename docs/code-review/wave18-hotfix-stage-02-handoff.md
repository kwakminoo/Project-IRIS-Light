# Wave 1.8 Hotfix — Stage 02 Handoff

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-S02-HANDOFF |
| 작성일 | 2026-11-30 |
| Goal | Unified Lifecycle / Qt teardown repair only |
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| Stage result | **PARTIAL** |
| Next | Stage **03** only — do **not** auto-start |

## 1. 결론

Stage 02는 teardown 메커니즘을 고쳤다. 타이머 정지·close phase 격리·`_app_closing`·audio release·H1 `release_webengine`에 더해, live memory 경로의 결정적 AV는 **UnifiedMonitorPanel PrintWindow 캡처 스레드가 Qt destroy와 겹친 GDI**였다 (`_monitor.stop(join)` + cancel). 빈 product MainWindow close **10/10 exit 0**. Live Memory post-fix **10/10 exit 0** (`live-memory-recheck-v2/`, 상세 `.tmp/wave18-hotfix/02/live-memory-av-fix-report.md`). Routine/Delegate live ×10은 미실시. Delegate functional은 04 소유.

## 2. What changed

| Path | Change |
|---|---|
| `iris/ui/window/lifecycle_close.py` | timers, phases, audio release, chat-worker disconnect/join, transcript release |
| `iris/ui/window/main_window.py` | `_app_closing`, early `_monitor.stop()`, phases, slot guards, transcript |
| `iris/ui/monitor/unified_monitor_panel.py` | `stop(join)` + capture cancel/join |
| `iris/ui/chat/transcript_h1.py` | `release_webengine()` |
| `iris/engine/runtime.py` | `shutdown` → `_stop_and_forget` (hello_pid) |
| `iris/ui/_check_lifecycle_close_exit.py` | scripted close smoke |
| `tests/test_wave18_product_lifecycle.py` | contracts (**18 passed**) |
| Docs | lifecycle-report, tracker, RCA, this handoff |
| Evidence | `.tmp/wave18-hotfix/02/` |

## 3. Root causes (separate)

| Defect | Mechanism (measured) | Classification |
|---|---|---|
| MEMORY-SIP-AV | Post-destroy: timers/audio/WebEngine + **UnifiedMonitor PrintWindow/GDI** vs Qt teardown | IMPLEMENTATION_DEFECT |
| ROUTINE-TEARDOWN-AV | Same teardown surface (timers/audio); live×10 not refilled | IMPLEMENTATION_DEFECT |
| DELEGATE-LIVE exit | Slot abort/`0xC0000409` share timer/late-callback hardening; functional → 04 | MIXED_CAUSE |

## 4. Verification (measured)

| Check | Result |
|---|---|
| pytest lifecycle | **18 passed** — `pytest-lifecycle-final.txt` |
| Scripted minimal close ×10 | **10/10 exit 0** |
| Product MainWindow close ×10 | **10/10 exit 0** after audio release (`product-close-exits.json`) |
| Live memory pre-WebEngine-fix | 1–3 exit 0; **#4 AV** (`live-memory-exits.json`) |
| Live memory post-monitor-fix | **10/10 exit 0 + functional PASS** (`live-memory-recheck-v2/`) |
| Live routine ×10 | **UNVERIFIED** |
| Live delegate exit ×10 | **UNVERIFIED** |

Source fingerprint: `.tmp/wave18-hotfix/02/source-fingerprint.json`

## 5. P0 / P1 / P2 for next stages

| Priority | Item | Owner |
|---|---|---|
| P0 | Context effective honesty | **03** |
| P1 | Live routine + delegate exit ×10 | 02 residual / 04+06 |
| P1 | Todo host proof, Skill reuse, GUI Mixed | 04 |
| P2 | Cloud C/F | user + 04/06 |
| BLOCKED | Clean Windows VM | 06/07 |

## 6. Open / BLOCKED

- Routine/Delegate live exit matrices **OPEN/UNVERIFIED**
- Memory exit path: teardown fix evidenced 10/10; keep watching for rare concurrent-harness pollution
- C model **BLOCKED**; F **BLOCKED_PENDING_USER_APPROVAL**; CLEAN-OS **BLOCKED**

## 7. Stage 03 entry package

Read first:

1. `docs/prompts/wave18-hotfix/00_MASTER_Common_Contract.md`
2. `docs/code-review/wave18-hotfix-execution-plan.md`
3. `docs/code-review/wave18-hotfix-verification-contract.md`
4. **This handoff** + tracker + root-cause matrix + lifecycle-report
5. Prompt: `docs/prompts/wave18-hotfix/03_HF_Context_And_Provider.md`

## 8. Forbidden

- Wave 2 / PRODUCTION GO
- Auto-start stage 03 in this session
- Commit/push unless user asks
- `os._exit(0)` fake clean exit

## 9. Implementation status word (stage only)

Stage 02 deliverables: **PARTIAL** (teardown fix + product 10/10 + live memory 10/10; routine/delegate live exit pending). Overall Hotfix **in progress**. Final GO only in stage 07.
