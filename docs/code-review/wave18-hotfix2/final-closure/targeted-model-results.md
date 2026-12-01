# Targeted model and context results

2026-12-01 KST. These are current-source diagnostic attempts. Historical Stage 02 cohorts (L 55/55 exact, F 43/55 exact, C zero) are separate and are not added to the denominators below. Official IDs are L `gpt-oss:20b` (local Ollama), C `openai/gpt-oss-20b`, and F `nvidia/nemotron-3-ultra-550b-a55b` on the approved NVIDIA free endpoint only. Current preflight is `.tmp/wave18-hotfix2/final-closure/model-preflight-current.json`: L and F tool/stream probes available; C exact ID absent from the authenticated 30-model free catalog, so C is `ENVIRONMENT_BLOCKED` without substitution.

| Model | Prescribed slot | Current result | Raw evidence |
| --- | --- | --- | --- |
| L | Native read | 1/1 exact, actual Sidecar/Host file search and read | `live-native/native-results.json` |
| L | MCP | 1/1 exact, actual MCP approval | `live-L-mcp-fixed.log` |
| L | Mixed Native + MCP | 1/1 exact, both Host paths | `live-L-mixed-fixed.log` |
| L | Shell | 1/1 exact after model retries; Host allowed execution once | `live-L-shell.log` |
| L | GUI Todo | 1/1 feature and lifecycle | `live-L-todo.log`, `gui-L-todo/summary.json` |
| L | GUI Delegate | 1/1 feature and lifecycle | `live-L-delegate.log`, `gui-L-delegate/summary.json` |
| L | GUI Routine | 1/1 feature, persisted CRUD and execution; final Qt exit 0 | `live-L-routine-final.log`, `gui-L-routine-final/summary.json` |
| L | Near-limit context | 1/1 executed; over-limit request correctly reports `MODEL_CONTEXT_OVERFLOW` before Host call. Task completion **failed** as expected at this boundary; safe usable input budget remains unproven. | `live-L-context-fixed.log`, `assert_context_boundary.py` |
| F | MCP | 2/3 exact; approval Host call 3/3. One answer wrapped the exact marker in Markdown bold. | `live-F-mcp.log`, `live-F-mcp/mcp-results.json` |
| F | GUI Todo | 1/2 complete; first attempt prematurely claimed completion, though Host persisted/restarted state. Second feature and lifecycle passed. | `live-F-todo.log`, `gui-F-todo/summary.json` |

The first L MCP and Mixed attempts failed because the inherited validator expected an obsolete MCP spec name and preview; the copied validator was corrected before the counted attempts. The first L Routine proof passed feature checks but its copied GUI harness had an interpreter cleanup crash; the final Qt cleanup cohort exited 0. The first near-limit L run returned a generic error; after the runtime error classification fix, a repeated request returned the explicit overflow result with no tool call. All these attempts and their raw logs are retained. No F discrepancy is called `MODEL_LIMITATION` because the contract's six attribution conditions have not all been met.

Advertised L context is 131,072; current loaded context was 64,000 in preflight, while the historical effective load was 4,096. Neither number proves a safe prompt budget after system text, tool schemas, and output reserve. Track B context and exact-output attribution remain `PARTIAL`.
