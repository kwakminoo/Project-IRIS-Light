# Wave 1.8 Hotfix — Independent verification

**RV-07 certification result: NO-GO.** This report certifies only the source in `.tmp/wave18-hotfix-verification/rv-00/source-fingerprint.json`: HEAD `fed0c882c6e363d3fb4576f1e47995ca20af6ecf`, branch `main`, with the recorded dirty working tree. Earlier Wave 1.8 and Hotfix 01–06 claims were treated as history. Product source and tests were not edited in this RV session.

## Environment and integrity

- Product Python 3.13.7; Ollama 0.40.15 with local `gpt-oss:20b`; RTX 5070 Ti 16 GB; RAM 50.5 GB. Active Owned Core slot `iris-agent.slot-272facc0f5fd4b6f` and PIN `a382af23f4c067d23463b5781958684c2cda82bc` matched the manifest.
- Stage 06 source/test fingerprint: 7/7 relevant hashes match. Two report hashes differ because reports were updated after that manifest. The RV manifest records 1,038 source/test/config/package/manifest files. No implementation source changed during RV.
- `dist/IRIS-Setup.exe` **exists**, correcting Stage 06's “missing” statement. Its SHA-256 `ED0E2ECE0C7821E904FD360952DBD5731F28A9DF1909C6B73EAEBC267FBE97BA` matches the pre-Hotfix Wave 1.8 artifact, so it does not package the current dirty source. No clean Windows VM or current-source Setup installation was available.
- NVIDIA calls used only the user-authorized free prototype endpoint, the existing Credential Store and synthetic data. No paid API, substitution, real user data, commit, release, migration or `legacy_migration_approved` change.

## Track results

| Track | Independent result | Decision-relevant limit |
|---|---|---|
| A — deterministic product correctness | **UNVERIFIED/PARTIAL**: focused host/Skill/lifecycle/context tests 47 PASS; FPR contract profile 17 PASS / 8 UNVERIFIED. | Existing tests inject sidecar stdout or mock tool handlers. No fixture injected solely at the model response boundary traversed Parser → Engine → Policy/Approval → Tool → Host Evidence → GUI/DB for the required positive and attack matrix. Live model success cannot substitute. |
| B — actual models | **PARTIAL**: local Native/MCP/Mixed 10/10 each, GUI Todo 4/5, Clarify 5/5, Delegate 3/5. Nemotron free endpoint preflight HTTP 200, Engine Native 1/1, corrected Mixed 2/2. | Todo/Delegate failures remain UNRESOLVED under the six-condition model-limitation rule. Nemotron sample is small, with no matched GUI/orchestration/Shell runs. NVIDIA Cloud20B ID absent from queried catalog and BLOCKED. |
| C — environment | **PARTIAL/BLOCKED**: local model and product paths ran; loaded Ollama context `/api/ps` was 4096. | FPR IDE product Control needs a running isolated product home; clean Windows current-source installer and live Voice profile are unavailable. Existing Setup is stale. |

Details and raw denominators: `wave18-hotfix-deterministic-results.md`, `wave18-hotfix-independent-model-comparison.md`, `wave18-hotfix-independent-lifecycle.md`, and `.tmp/wave18-hotfix-verification/`.

## RV-03–05 observations

- Product MainWindow close: 10/10 fresh processes exit 0. Local GUI Memory CRUD 1/1, Routine 1/1, Mixed tools 1/1; Delegate 3/5. Memory, Routine and Delegate **each** need ten live fresh-process lifecycle runs; the MainWindow close sample does not count for those. Full interruption/cancellation and child cleanup matrix is not certified.
- Security/runtime focused pytest: 45 PASS / 1 SKIP; three runtime independence/authority guards PASS. No unauthorized execution or duplicate side effect was observed in sampled runs, but live attack and human GUI denial coverage is incomplete.
- Hermes CSV: 202 rows (R16/T41/X31/D9/P105), status PASS5/PARTIAL13/UNVERIFIED184; seven W18 investigation rows remain UNVERIFIED. Classification does not establish live equivalence. PIN and manifest match.
- Full `python -m pytest -q tests --tb=line`: **1431 passed, 3 skipped, exit 0**; independent `-rs` repeat yielded the same result. Skips: native OLE test requires visible desktop, Qwen TTS installed-signature test requires `.venv-voice`, and opt-in live Gateway test requires `IRIS_WAVE17_LIVE=1`. Focused `CachedModelResolveTests`: 3 passed. FPR-13 with live, GUI and lifecycle: **24 PASS / 1 UNVERIFIED / 0 FAIL**. The missing scenario is IDE product Control. GUI process approval independently passed five additional fresh-process runs, after Stage 06 had recorded an access violation. This improves confidence for that specific path but does not establish the native crash's root cause or full interruption stability.
- Independently executed `gateway-mcp`, `gateway-restart` and `mcp-timeout` all exited 0. The fixture Gateway/MCP success does not certify every specified transport, human approval, connector or attack path.

## Failure preservation and classification

| Observation | Classification | Evidence and disposition |
|---|---|---|
| Initial four Nemotron Mixed attempts returned `COMPLETION_UNVERIFIED` despite successful tool calls | **TEST_HARNESS_DEFECT** | New harness prompted a relative path while Host Evidence returned an absolute path. IRIS correctly rejected mismatch. Original failures retained; harness changed to `OUT.resolve()` and two later runs PASS. |
| Local Todo attempt 1 of 5 did not finish under the harness's exact proof-token count | **UNRESOLVED** | Model made an extra read-only `get_state` call; no unauthorized/double side effect seen. Full deterministic E2E and matched-context proof absent. |
| Local Delegate attempts 2 and 5 of 5 failed | **UNRESOLVED** | Invalid model arguments were safely rejected; attempt 5 also failed at aggregate after a successful child spawn. IRIS did not claim completion. Six-condition model-limitation proof incomplete. |
| Stage 06 approval GUI access violation | **UNRESOLVED historical crash**, current sample PASS | FPR full run plus five repeat runs exit 0. Intermittent root cause and complete matrix remain unverified. |
| NVIDIA `openai/gpt-oss-20b` absent; clean VM absent; existing Setup stale | **ENVIRONMENT BLOCKED / artifact mismatch** | No model substitution or clean-OS PASS claimed. |

## Nine original defect IDs, current independent disposition

| ID suffix | Status | Basis |
|---|---|---|
| PYTEST-TTS-HF | **CLOSED for current contract** | Full pytest and CachedModelResolveTests green. |
| TODO-HOST-PROOF | **PARTIAL** | Positive GUI 4/5, extra proof read in 1/5; full Track A missing. |
| CONTEXT-EFFECTIVE | **PARTIAL** | `/api/ps` 4096 and focused honesty tests; long/overflow product matrix missing. |
| MEMORY-SIP-AV | **PARTIAL** | Current Memory GUI 1/1 and generic close 10/10; this RV did not repeat ten live Memory exits. |
| ROUTINE-TEARDOWN-AV | **PARTIAL** | Current live Routine 1/1 exit 0; ten live fresh processes missing. |
| DELEGATE-LIVE | **PARTIAL** | 3/5 functional; two safely rejected bad arguments; ten live exit runs missing. |
| SKILL-REUSE | **PARTIAL** | Focused Skill contracts green; independent live reuse/failure matrix missing. |
| GUI-TOOLS-MIXED | **PARTIAL** | Current actual GUI 1/1 PASS, local headless 10/10; broader GUI repeat/lifecycle scope missing. |
| CLEAN-OS | **BLOCKED** | No clean VM and current-source Setup. |

## Reproduction entry points

All commands ran from repository root with `.venv\Scripts\python.exe`. Exact logs, result JSON and source manifest are under `.tmp/wave18-hotfix-verification/rv-00` through `rv-05`.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests --tb=line
.\.venv\Scripts\python.exe -m iris.system._check_fpr13_runner --include-live --include-gui --include-lifecycle --out-dir .tmp/wave18-hotfix-verification/rv-05/fpr13-full
.\.venv\Scripts\python.exe -m iris.ui._check_fpr_product_gui process
.\.venv\Scripts\python.exe -m scripts.validate_wave17 gateway-mcp --out .tmp/wave18-hotfix-verification/rv-05/gateway-mcp
.\.venv\Scripts\python.exe -m scripts.validate_wave17 gateway-restart --out .tmp/wave18-hotfix-verification/rv-05/gateway-restart
.\.venv\Scripts\python.exe -m scripts.validate_wave17 mcp-timeout --out .tmp/wave18-hotfix-verification/rv-05/mcp-timeout
```

No P0 or confirmed unsafe execution was observed in the measured samples. The **development blockers are evidence gaps and unresolved foundational P1 risk**, not a claim that every untested path is defective. The bounded return queue and 15-Gate status are in `wave18-hotfix-final-verdict.md` and `wave18-hotfix-gate-results.md`.
