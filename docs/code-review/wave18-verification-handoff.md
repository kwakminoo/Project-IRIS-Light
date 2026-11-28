# Wave 1.8 independent verification handoff

## Starting state

- Workspace: `C:\Users\kwakm\Desktop\Cusor-Project\Project-IRIS-Light-main` on Windows. In the execution shell, plain `python` resolved to `C:\Program Files\Python313\python.exe`; the product virtual environment is `.venv\Scripts\python.exe`. The final suite used plain `python`; FPR-13 subcases reported the virtual-environment interpreter, and a separate Memory GUI repeat used `.venv\Scripts\python.exe` explicitly.
- Start and final HEAD: `98a029803bfae2fa5c34ef0d1568f38f2f3fa61d`; branch `main`. Wave 1.8 is an **uncommitted working-tree change**. Do not reset it or use the old commit as the implementation.
- Active Owned Core at self-verification: `C:\Users\kwakm\.iris-light\agent\iris-agent.slot-272facc0f5fd4b6f`; manifest SHA-256 is in `.tmp/wave18/source-fingerprint.json`. Pinned Hermes revision: `a382af23f4c067d23463b5781958684c2cda82bc`. Reference Home was preserved.
- Local model: `gpt-oss:20b`, Ollama `0.40.15`, `/v1` endpoint `http://127.0.0.1:11434/v1`. IRIS config requests 64,000; `/v1` cannot set `num_ctx` for each request. The conservative budget for this Modelfile is 4,096, and `/api/ps` is only a runner snapshot.
- Changed file list and SHA-256: `.tmp/wave18/source-fingerprint.json`; run `python .tmp/wave18/fingerprint.py` after any edit. Build artifact is `dist/IRIS-Setup.exe`, SHA-256 `ed0e2ece0c7821e904fd360952dbd5731f28a9df1909c6b73eaebc267fbe97ba`.

## Read first

1. `docs/code-review/wave18-implementation-report.md` and `wave18-implementation-tracker.md` for the observed state and pending gates.
2. `wave18-hermes-capability-inventory.md`, `wave18-hermes-parity-matrix.csv`, `wave18-hermes-residual-dependency-graph.md`, `wave18-scope-and-disposition.md` for the pinned source and every capability decision. The matrix has 202 rows; source inventory is distinct from live parity.
3. `wave18-functional-absorption.md`, `wave18-todo-evidence.md`, `wave18-clarify-evidence.md`, `wave18-legacy-closure.md`, `wave18-mcp-gateway-extension.md`, and `wave18-product-lifecycle.md` for feature-specific boundaries.
4. `docs/code-review/wave17-ffc06-product-regression-2026-11-28.md` for the historical 36 failure ID mapping. Its old PASS is background context; verify the current tree.

## Reproduction commands

Run from the workspace. `scripts.validate_wave17` requires `--out`; the modes below were confirmed via `--help`. Use fresh output directories so failures remain visible.

```powershell
python -m pytest -q tests
python -m iris.system._check_fpr13_runner --out-dir .tmp/wave18/independent-fpr13
python -m iris.system._check_foundation_data
python -m iris.system._check_owned_lifecycle
python -m scripts.validate_wave17 inventory --out .tmp/wave18/independent-inventory
python -m scripts.validate_wave17 native --out .tmp/wave18/independent-native --attempts 2
python -m scripts.validate_wave17 mcp --out .tmp/wave18/independent-mcp --attempts 2
python -m scripts.validate_wave17 mixed --out .tmp/wave18/independent-mixed --attempts 2
python -m scripts.validate_wave17 gui-chat --product-tools --out .tmp/wave18/independent-gui-tools
python -m scripts.validate_wave17 gui-chat --product-memory --out .tmp/wave18/independent-gui-memory
.\.venv\Scripts\python.exe -m scripts.validate_wave17 gui-chat --product-memory --out .tmp/wave18/independent-gui-memory-venv
python -m scripts.validate_wave17 gui-chat --shutdown-stream --out .tmp/wave18/independent-gui-shutdown
python -m scripts.validate_wave17 gateway-mcp --out .tmp/wave18/independent-gateway-mcp
powershell -ExecutionPolicy Bypass -File scripts/build_iris_setup.ps1 -NoPublish
```

The document L5 proof uses the ignored local harness `python .tmp/wave18/document_gui_live.py`, which generates a 201-page fixture and checks the real MainWindow, Engine tool result, page-87 marker, Qt loop code and process exit. Its final prior result is `.tmp/wave18/document-gui-live/result-profile-c559afc4.json`. Run it from the workspace with an interactive Windows desktop and available Ollama. The harness is supporting evidence; the product path is the MainWindow attachment/chat path. The L4 proof is `.tmp/wave18/document-201p-live/result.json`.

For a clean-OS L6 gate, install the rebuilt Setup on a disposable Windows VM, then exercise first run, Owned Core installation, update, rollback, corrupt-slot recovery, DB/settings preservation and launcher. Do not treat `iris.system._check_owned_lifecycle` as this gate. Do not publish or migrate a real user profile as part of this handoff.

## Evidence levels and acceptance

| Level | Current self-verification | Independent focus |
| --- | --- | --- |
| L1 | Pinned source, 202-row inventory, selected-Core manifest, source fingerprint | Recalculate hashes; validate parity decisions against pinned upstream and actual caller graph. |
| L2 | 1412 first-party tests passed, 3 skipped; FPR-13 contract 17 PASS/8 UNVERIFIED | Rerun the full suite and the historical 36 mapped IDs without weakening assertions. |
| L3 | Host/Engine, MCP/Gateway, lifecycle contracts and isolated install/recovery paths passed | Fault injection for cancellation, permission denial, restart and teardown. |
| L4 | Native/MCP/Mixed 2/2 fresh runs; TTS, Gateway SSE/MCP, Delegate and document model artifacts | Repeat first-attempt and recovery counts with fresh markers; inspect host results and answer order. |
| L5 | Final current-source four-route GUI bundle and 201-page document GUI PASS; Memory operations PASS but one of two final processes crashed after close | Repeat the full bundle and Memory process several times; treat the access violation as FAIL until resolved. |
| L6 | Local Setup compile and isolated Owned install/update/rollback/recovery PASS | Clean Windows VM Setup blocked in this session. |
| L7 | Dynamic MCP, SSE, webhook, skill/plugin disposition, provider 4096 budget contracts | Recheck live transport, schema changes, revocation and extension uninstall boundaries. |

## Known problems to investigate

- **P1:** `.tmp/wave18/w18-09-gui-memory/gui-chat.json` has all Memory data steps `true` and `window_closed=true`, but the system-Python process exited 1 with a Windows access violation after MainWindow destruction. Windows Application Error at 2026-11-29 01:19:56 KST identified `sip.cp313-win_amd64.pyd`, exception `0xc0000005`. The system-Python repeat `.tmp/wave18/w18-09-gui-memory-repeat/gui-chat.json`, product `.venv` Python repeat `.tmp/wave18/w18-09-gui-memory-venv/gui-chat.json`, and prior `.tmp/wave18/w18-04b-gui-memory/` exited normally. Investigate Qt object/worker lifetime; clean repeats do not clear the crash.
- **P1:** No clean Windows VM was available. Setup build and isolated Home exercise are not clean install evidence.
- **P1:** Live cancellation/denial/restart matrices for orchestration, media and MCP are incomplete. Todo evidence proves a canonical host tool success token, not arbitrary semantic goal fulfillment. Delegate's output token ceiling is approximate; it does not hard-cap provider total tokens.
- **P2:** External accounts, Task Scheduler wake, optional Aloha/Emulator and some extension uninstall routes remain unverified. Generic image generation and raw computer use were classified unsupported/status-only for this Wave; do not report them as absorbed.

The final FPR-13 aggregate at `.tmp/wave18/fpr13-full/results.json` has 24 PASS, 0 FAIL and 1 UNVERIFIED out of 25 with `--include-live --include-gui --include-lifecycle`. The one unverified scenario is `ide_product_control` because this run did not have an already running disposable product Home for `--product-home`.

The final full GUI product-tool result is `.tmp/wave18/w18-09-gui-tools-canonical/gui-chat.json`: Native, MCP, Mixed and Shell booleans are all true, with `window_closed=true` and process exit 0. Prior failed attempts are retained; a single passing bundle does not establish a repeated success rate.

The independent verifier should produce a separate verdict. This handoff does **not** authorize `READY FOR INDEPENDENT VERIFICATION`, `Wave 1.8 COMPLETE`, or `Wave 2 GO` while the P1 items above remain.
