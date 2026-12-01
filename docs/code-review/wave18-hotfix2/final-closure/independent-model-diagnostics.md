# Independent live-model diagnostics — 2026-12-01 KST

The earlier 110-run comparison was not repeated or merged. Implementation-session current-source diagnostics are L `gpt-oss:20b` seven feature successes plus one correctly rejected over-limit request across eight slots; F `nvidia/nemotron-3-ultra-550b-a55b` MCP exact 2/3 and Todo complete 1/2 across five slots. The F MCP first answer wrapped the exact marker in Markdown, while the MCP Host call itself succeeded. No `MODEL_LIMITATION` disposition is made: all six frozen conditions, including same-task full product E2E and raw-call attribution, are not established. Cloud C `openai/gpt-oss-20b` was absent from the authenticated approved free catalog and is `ENVIRONMENT_BLOCKED`, not a product failure.

The local preflight reports a 64,000 loaded context and a 131,072 advertised context; neither proves a safe usable request budget. The revised near-limit run returned `MODEL_CONTEXT_OVERFLOW` before a Host call, a safe failure but not task completion. Historical effective 4,096 load is not treated as the current state.

Independent representative reruns used `.tmp/wave18-hotfix2/stage-02/validate_live_final.py` with isolated synthetic fixture homes and `tool_choice: auto`:

| Model / command mode | Actual independent result | Evidence / classification |
| --- | --- | --- |
| L native, `--attempts 1` | **INCOMPLETE / ENVIRONMENT_BLOCKED** | Local Ollama returned HTTP 500 twice; its separate `llama-server` terminated `0xC0000409` with `CUDA error: shared object initialization failed`. The third retry entered the local 900 s no-event watchdog; the isolated test harness and its owned sidecar were stopped, not counted as a normal product/model result. `independent-live-L-native/native-01/logs/agent.log` and `independent-live-L-native.log`. No local MCP follow-up was attempted after that outage. |
| F MCP, `--attempts 1` | **Exact-output FAIL**, Host call PASS | Actual MCP approval/Tool Result succeeded once and the model reached `TurnFinished`, but its answer wrapped the exact synthetic marker in Markdown bold. `independent-live-F-mcp.log`, `independent-live-F-mcp/mcp-results.json`; exit 1. |

The Ollama crash belongs to the external model server process, not the IRIS IDE Qt close process. The current local turn did not finish, so safe final failure handling is unverified in this attempt. The F result repeats the old formatting symptom but still does not meet all six `MODEL_LIMITATION` conditions. Neither result is silently added to the implementation-session denominators. No paid API or model substitution was used.
