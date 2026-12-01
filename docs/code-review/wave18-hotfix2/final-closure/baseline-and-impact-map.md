# Baseline and impact map

2026-12-01 KST. Starting branch `main`, HEAD `954c024277196716f9b198fccda7abbd7464408b`, clean worktree, Windows/Python 3.13.7. The prior independent fingerprint describes an earlier source tree and is historical only. Current hashes are in `final-source-fingerprint.json`.

| Change | Main call boundary | Affected checks |
| --- | --- | --- |
| Unified approval | `ActionRegistry` → `human_confirm_decision` → Shell Box → ledger → handler; separate `process.manage` card | policy, ledger, GUI click, IDE, Process, MCP, cancellation |
| Native close | `MainWindow.closeEvent` → worker cancellation/drain → IDE cleanup | GUI IDE functional close, pending approval, OCR, singleton, pytest exit |
| Execution History | user turn/Engine/approval/terminal hooks → SQLite → Wiki reading view | privacy, DB, RAG exclusion, persistence, delete, lifecycle |
| Context/model/Hermes | Engine/provider/Host evidence, seven essential capability rows | deterministic provider tests, representative live turns, attribution review |

The earlier 1459P/3S full pytest, 24P/1U FPR, 9/9 IDE functions with native close crash, and Stage 02 live cohorts are comparison evidence. Changed shared code requires fresh checks. No real user profile or conversation is used as a fixture.
