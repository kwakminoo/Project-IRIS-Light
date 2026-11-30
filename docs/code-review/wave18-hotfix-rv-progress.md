# Wave 1.8 Hotfix — Independent RV progress

Source: `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` on `main`, dirty working tree. Independent manifest: `.tmp/wave18-hotfix-verification/rv-00/source-fingerprint.json`.

| Procedure | Status | Evidence / finding |
|---|---|---|
| RV-00 Baseline | COMPLETE | Stage 06 source/test hashes 7/7 match; two report hashes changed after the stage manifest. Product Python 3.13.7, Ollama 0.40.15, `gpt-oss:20b` installed, RTX 5070 Ti 16 GB, RAM 50.5 GB. PIN matches manifest. `dist/IRIS-Setup.exe` exists; clean Windows VM unverified. |
| RV-01 Deterministic | PARTIAL | Focused host/skill/lifecycle/context tests 47 PASS; FPR contracts 17 PASS / 8 UNVERIFIED. Host evidence tests inject sidecar stdout and mock tool handlers, so they are L2/L3 support, not the required provider-boundary product E2E. Evidence `rv-01/`. |
| RV-02 Model | PARTIAL | L Native/MCP/Mixed 10/10 each; GUI Todo 4/5, Clarify 5/5, Delegate 3/5. F free endpoint preflight all 200; Engine Native 1/1 and corrected Mixed 2/2 PASS. Four earlier Mixed failures were harness-relative-path errors. C absent from current 30-ID catalog. F/GUI/Shell full target sample and Control E2E unverified. Evidence `rv-02/`. |
| RV-03 Lifecycle / Product | PARTIAL | Real MainWindow close 10/10 exit 0; GUI Memory 1/1 and Routine 1/1 functional+exit 0; GUI Mixed 1/1; Delegate 3/5 functional, two safe invalid-argument failures. Required live Memory/Routine/Delegate exit ×10 and broad product interruption matrix unverified. Context `/api/ps` 4096. Evidence `rv-03/`. |
| RV-04 Parity / Security | PARTIAL | Independent CSV tally 202 rows, PASS 5, PARTIAL 13, UNVERIFIED 184; seven W18 needs-investigation rows still unverified. Focused security/runtime tests 45 PASS / 1 SKIP, three runtime guards PASS. Full live attack matrix unverified. Evidence `rv-04/`. |
| RV-05 Regression / Install | PARTIAL | Full suite 1431P/3S twice; skip reasons recorded. CachedModelResolveTests 3P. FPR-13 full 24 PASS / 1 UNVERIFIED (IDE product Control); process approval GUI fresh repeat 5/5 exit 0. Gateway-MCP, Gateway-restart, MCP-timeout exit 0. Existing Setup is pre-Hotfix; no clean VM. Evidence `rv-05/`. |
| RV-06 Gates | COMPLETE — NO-GO | Frozen 15 Gates, A/B/C status and bounded return queue in `wave18-hotfix-gate-results.md` and `wave18-hotfix-final-verdict.md`; evidence `rv-06/`. |
| RV-07 Handoff | COMPLETE — BLOCKED | U07–U11 handoff and Wave 3 purpose preserved. Wave 2 work not started. Evidence `rv-07/`. |

No implementation source or test has been changed in this RV session. PASS is not inherited from stages 01–06.
