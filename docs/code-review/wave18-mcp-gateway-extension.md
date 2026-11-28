# W18-07 — MCP, Gateway and extension reliability

## Implemented

- Signed connector deliveries can retry after a transient Gateway rejection. A reservation is released only when the event is still unbound and `_start` created no run. A delivery already bound to a run remains replay protected; a failed start that created a run also remains reserved.
- `GET /v1/agent/runs/{id}/events` supports `Accept: text/event-stream` with `id`, `event`, `data`, and `Last-Event-ID` replay. The default remains NDJSON. Both formats share the stream capacity limit and per-event authorization recheck. Capabilities report `events: ndjson` and `event_streams: [ndjson, sse]`.
- Native MCP settings now support update and remove in the existing atomic config writer. Update changes the model revision, so stale discovered bindings fail their config fingerprint check. The MCP dialog exposes simple STDIO update, enable/disable, and confirmed remove. Disabled servers cannot be selected from the dialog or exposed to model discovery. Simple STDIO edits preserve unrelated config fields.
- `mobile-mcp` is an Iris-managed seed: setup and health sync restore it if missing. Its Remove control is disabled and the manager rejects removal; users can disable it persistently.

## Evidence by level

| Path | Evidence | Result |
| --- | --- | --- |
| Webhook transient rejection, accepted replay, failed start after run creation | `tests/test_wave18_mcp_gateway_extension.py` | 429 delivery retries as 202; bound or started delivery remains 409 on replay |
| Gateway NDJSON/SSE and cursor | Same focused test file | HTTP `Accept: text/event-stream` frames and `Last-Event-ID`; default NDJSON unchanged |
| Gateway signed connector lifecycle | `python -m iris.system._check_gateway_webhook_connector` | Signature, duplicate, expired signature, channel, disconnect/reconnect, revocation pass |
| Native MCP STDIO Tools/Resources/Prompts | `tests/test_wave17_native_mcp.py` | Installed SDK fixture passes; discovery does not invoke tools |
| Native MCP Streamable HTTP and SSE | `tests/test_wave17_native_mcp.py` | Loopback HTTP fixtures pass, including auth header and discovery/call |
| Multi-server name collision, reconnect, serialization, timeout | `python -m iris.mcp._check_multiserver_reconnect` | Pass; timeout reports `execution_uncertain` |
| Schema change after approval | `python -m iris.mcp._check_schema_refuse_after_approval` | Refused before execution |
| MCP settings and dialog lifecycle | `tests/test_wave18_mcp_gateway_extension.py` | Register/update/disable/enable/remove, binding invalidation and config preservation pass |
| Gateway auth, scoped token, session ownership, cancel, search, restart | `tests/test_wave17_native_gateway.py` | Fixture pass; live model test in that file skipped by default |
| Real local model Gateway SSE | `.tmp/wave18/gateway-sse-live/result-profile-5ff50324.json` and its `engine.log` | **PASS**: `gpt-oss:20b`, InternalSidecar, 15 sequenced SSE events plus heartbeat, grounded final marker, owned session, foreign principal 404, revoked token 401; sidecar PID 51288 exited |
| Real local model Gateway MCP approval | `.tmp/wave18/gateway-mcp-w18/gateway-result.json` and its `engine.log` | **PASS**: MCP host TOOL_RESULT `ok=true`, scoped token approval denied 401, Control approval 200, grounded reply, restart session/run/search restored, shutdown 0.309 s; sidecar PID 49340 exited |

Final relevant checks: `python -m pytest -q tests/test_wave18_mcp_gateway_extension.py tests/test_wave17_native_mcp.py tests/test_wave17_native_gateway.py` — 22 passed, 1 live skip. The isolated sync check `tests/test_hermes_iris_control_sync.py` also passed. Both live turns used isolated output directories, no external `:8642` Gateway. `ollama ps` was empty after explicit model stop.

## Remaining work and limits

- The GitHub installer can install MCP and Skill content, and custom Skill removal exists. It has no paired removal for installed GitHub MCP source files or project `.iris/mcp.json` entries. The MCP dialog removal removes only an Iris Agent `config.yaml` registration. IDE Open VSX installation has no matching deployed plugin removal path. These require source ownership and isolated removal/rollback contracts before product claims of complete extension uninstall.
- The dialog intentionally edits only simple STDIO configurations. HTTP/SSE servers and entries containing URL, headers, environment secrets, or a working directory require explicit `config.yaml` editing. No credential is displayed in the dialog.
- MCP cancellation has a process kill path in `NativeMCPManager`, but this stage did not run a dedicated live cancellation fixture. The timeout fixture covers `execution_uncertain`; external MCP accounts and services were not used.
- `mobile-mcp` is deliberately managed by Iris. `ensure_mcp_in_config`, called by setup and `IrisAgentHealthWorker` sync, restores that exact name when absent. Its UI therefore does not claim removal; disabling keeps it out of model discovery.
- Public TLS exposure, external OAuth, new messaging platforms, and a marketplace were outside W18-07 scope.
