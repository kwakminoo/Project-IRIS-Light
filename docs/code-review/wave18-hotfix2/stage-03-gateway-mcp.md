# Stage 03 — Gateway and MCP

Date: 2026-12-01 KST. **PARTIAL.** Current-source focused command: `.venv\Scripts\python.exe -m pytest -q tests/test_wave17_native_mcp.py tests/test_wave17_native_gateway.py tests/test_wave18_mcp_gateway_extension.py tests/test_hermes_gateway_diagnostics.py --tb=line` → **41 passed, 1 skipped, exit 0**. The skip is the opt-in live Gateway test requiring `IRIS_WAVE17_LIVE=1`; the three targeted live checks below were run explicitly. Log: `.tmp/wave18-hotfix2/stage-03/gateway-mcp-pytest.log`.

| Path | Evidence | Status |
| --- | --- | --- |
| Gateway MCP, auth, scoped approval, restart | `python -m scripts.validate_wave17 gateway-mcp --out .tmp/wave18-hotfix2/stage-03/gateway-mcp` → exit 0. Booting 503, bad/missing token 401, ready 200, wrong-scope approval 401, Control approval 200, grounded reply, session/run/search after restart. | PASS for this local path |
| Gateway restart without MCP | `python -m scripts.validate_wave17 gateway-restart --out .tmp/wave18-hotfix2/stage-03/gateway-restart` → exit 0; session/run/search survived restart. | PASS for this local path |
| MCP timeout | `python -m scripts.validate_wave17 mcp-timeout --out .tmp/wave18-hotfix2/stage-03/mcp-timeout` → exit 0; actual timeout in 4.854 s, `execution_uncertain=false`. | PASS for this local path |
| STDIO MCP | `test_owned_stdio_sdk_discovers_resources_without_invoking_tools`: tool/resource/prompt discovery, schema change rejection, then authorized invocation. | PASS at isolated SDK/manager layer |
| MCP streamable HTTP and SSE | Parametrized `test_http_auth_and_discovery`: both transports and Authorization behavior. Gateway SSE replay is separately tested by `test_gateway_sse_stream_and_last_event_id_preserve_ndjson`. | PASS at isolated transport layer |
| Registration/unregistration, inactive exposure | Config lifecycle, GUI dialog enable/disable/remove, disabled/invalid/unregistered no-spawn, inactive catalog status and disabled use button. | PASS at contract/UI component layer |
| Permission revocation, approval/denial | Scoped bindings invalid after config/schema change; token rotate/revoke; Gateway approval requires Control bearer; rejected signed webhook and bounded retry cases. | PASS at contract/integration layer |
| Human MCP approval and denial in actual MainWindow | No human decision pair was executed. | UNVERIFIED |
| Remote connector credentials and external service recovery | No external account or endpoint was used; no implemented transport is claimed absent merely because this run did not exercise it. | UNVERIFIED |

Raw live results: `.tmp/wave18-hotfix2/stage-03/{gateway-mcp,gateway-restart,mcp-timeout}/`. The successful Gateway MCP check used the local model and synthetic fixture server. Gateway SSE and MCP SSE are different surfaces. Current code and focused tests establish implementations for STDIO, streamable HTTP, SSE, registration and token revocation; **no requested path was confirmed unimplemented**. External Hermes `:8642` remains a legacy diagnostic path, not a required product Gateway dependency.
