# Independent verification handoff

Reproduce against `final-source-fingerprint.json` before making a judgment; HEAD alone omits the uncommitted implementation. Current manifest is 1,037 source inputs with aggregate SHA-256 `5674718249082aba76d61f36ae7fa4ededdefde64d0e6b00a1848f4718cfaeca`. Baseline is `954c024277196716f9b198fccda7abbd7464408b` on `main`. The prior independent fingerprint in the parent folder is historical. Verify every path/hash in the current manifest and preserve all failed logs.

## Evidence by track

- **A — deterministic product:** `tests/test_unified_approval_contract.py`, `test_execution_history.py`, `test_history_embed_cancel.py`, `test_ollama_cleanup_shutdown.py`, `test_wave18_hotfix2_provider_e2e.py`, existing IDE/Process/lifecycle checks. GUI Process click and IDE functional shutdown logs are under `.tmp/wave18-hotfix2/final-closure/`. Whole-product Provider→MainWindow→DB→Wiki coverage remains partial.
- **B — live model:** current eight L and five F diagnostic slots are itemized in `targeted-model-results.md`, with raw logs under `.tmp/wave18-hotfix2/final-closure/`. The L near-limit slot proves explicit safe overflow, not successful completion; F MCP 2/3 exact and Todo 1/2 complete. Earlier L/F cohorts are in `../stage-02-model-results.csv` and Stage 04 reports; do not merge denominators. Current preflight found C exact ID absent from the approved free catalog.
- **C — environment/lifecycle:** original Qt fatal and secondary Python native AV logs, new ten-run IDE cohorts, representative Process/OCR/Browser exits, and final pytest log. Clean Windows install remains `DEFERRED_RELEASE` and was not attempted.

## Independent checks to request next

1. Rehash current files; examine the initial failures and their post-fix proof without discarding the failing runs.
2. Replay an actual GUI approval/denial for an IDE action and MCP action, including revocation, connection loss and argument mutation.
3. Run a single fully wired scripted-Provider→real GUI approval→Host Evidence→chat DB→Wiki Execution History E2E, plus negative/duplicate/cancellation cases.
4. Trace default FTS/vector/reindex/cloud-context paths and free-text privacy under opt-in History; verify the newly linked Gateway/Routine source surfaces and shutdown completion.
5. Reproduce a near-limit GUI/Engine local turn and raw-call comparison for historical MCP/Todo/Delegate/Routine failures; apply all six MODEL_LIMITATION conditions.
6. Re-evaluate D01–D15 without silently turning PARTIAL or `DEFERRED_RELEASE` into PASS.

The implementation session cannot declare Wave 2 GO. Release and migration require the separately scheduled clean Windows and real equipment/account checks.
