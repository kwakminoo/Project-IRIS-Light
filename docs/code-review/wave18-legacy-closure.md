# W18-06 legacy dependency closure

## Result

The normal Iris turn uses the Owned Agent Core in `~/.iris-light/agent`, the Iris sidecar, and SpeakTools. It does not start the external Hermes `:8642` gateway or register the retired `iris-control` MCP. The bundled Core still contains upstream-compatible modules and names; those are retained for install, import, and diagnostic compatibility. No legacy files or user Reference Home content were deleted.

One setup bug was fixed: `sync_iris_control(home=owned)` wrote `owned/config.yaml` but verified disabled terminal/browser toolsets in the default home. `read_iris_agent_disabled_toolsets` and `verify_iris_agent_terminal_disabled` now accept the same optional home and the sync passes its target. Default callers retain their default-home behavior. This matters when a fresh or isolated Owned Home differs from the running profile.

## Dependency disposition

| Element | Disposition | Evidence and reason |
| --- | --- | --- |
| `vendor/iris-agent-core` and `vendor/iris-agent-runtime/PIN` | KEEP_CORE | `iris_agent_install._materialize_owned_core` stages the bundled source; install verifies `SOURCE_MANIFEST.json` and pinned revision. No production install requires a fresh Nous clone. |
| Iris sidecar, SpeakTools, NativeMCPManager and product control surface | KEEP_CORE | `_sidecar_main.py` binds `model_tools.handle_function_call` to Iris dispatch; `tools.registry.dispatch` is guarded. The existing original-registry check passes. |
| Bundled `model_tools`, `tools.registry`, `agent.tool_executor`, `tools.tool_search_validation`, `tools.mcp_tool_agent` | KEEP_COMPAT | Dynamic imports in the sidecar and bundled Core require these interfaces. Their presence does not authorize a second product dispatch path. |
| `iris_agent_cli` and `hermes_cli` | KEEP_COMPAT | The active Owned slot imports both; `hermes_cli.__path__` resolves to `iris_agent_cli`, and `hermes_cli.main` forwards to it. `pyproject.toml` points the `iris-agent` and `iris` scripts to `iris_agent_cli.main`. |
| Absorbed terminal/browser/file/web toolsets | KEEP_CORE | Bundled and active `toolsets.py` contain `IRIS_ABSORBED_TOOLSETS`; the original tool registry is blocked on Iris turns. The install overlay helper remains for update/rebase compatibility. |
| `iris_agent_control_sync.py`, skills and SOUL sync | KEEP_CORE | These write only the selected product Home and install bundled `integrations/hermes-skills` and `integrations/hermes-soul` assets. The historical directory names are package paths, not a separate runtime. The selected-home verifier was repaired here. |
| `integrations/hermes-mcp/iris_control_stdio_entry.py` and `mcp_servers.iris-control` | RETIRE_VERIFIED for product registration; KEEP_COMPAT for the file | `sync_iris_control` scrubs the MCP entry even when a legacy entry exists; the product no-MCP check passes. The entry file is retained because package and compatibility references still exist. |
| External `iris_agent_gateway.py` Hermes `:8642` server | ISOLATE_DIAGNOSTIC | `ensure_iris_agent_runtime(start_gateway=False)` is the default. Product warm/setup/health callers do not request start; the no-gateway-spawn check passes. Explicit legacy API and diagnostics remain callable, so this is not a claim that the code is physically gone. Its child `HERMES_HOME` points at Owned Home. |
| `NativeGateway` HTTP listener | KEEP_CORE, opt-in | `iris/ui/control_bindings.py` starts it only with `http_enabled` and `IRIS_NATIVE_GATEWAY_ENABLED=1`; it is distinct from external Hermes `:8642`. |
| Existing `%LOCALAPPDATA%/hermes` user Reference Home and migration reader | REFERENCE | `migrate_legacy_agent_home` copies selected data to product Home once and preserves the source. `ensure_iris_agent_home` selects product Home without fallback. The phase-4 temp-home check verifies source preservation. |
| `integrations/hermes-plugins` and its manual legacy-path README | ISOLATE_DIAGNOSTIC | No active product importer was found. The README still names a legacy manual install path; no product dependency or safe removal proof was found. |
| Legacy gateway, reverse CLI shim and compatibility entry physical deletion | BLOCKED | Existing import, setup, package and diagnostic callers still reference them. Deletion needs a fresh packaged-install and recovery proof, so no physical deletion was attempted. |

`MIGRATE_CALLERS` is complete for the concrete selected-home verification caller found in this pass. This audit found no product caller requesting `start_gateway=True`; it does not prove there are no third-party callers of the public legacy API.

## Checks and observed boundaries

- Red-first contract: `test_terminal_policy_verifies_selected_owned_home` originally failed because the verifier did not accept `home`; after the fix, both new tests pass. The second test syncs an isolated Owned Home and confirms a different Reference Home config remains byte-for-byte unchanged.
- Focused and setup tests: `python -m pytest tests/test_wave18_legacy_dependency.py tests/test_setup_protocol_inference.py tests/test_setup_protocol_choice.py tests/test_iris_agent_install_rollback.py -q` → **26 passed, 9 subtests**.
- Product guards: `python -m iris.system._check_product_no_gateway_spawn`, `_check_product_no_iris_control_mcp`, `_check_speaktools_single_authority`, `_check_iris_agent_cli_rename`, `_check_iris_agent_package_identity`, and `python -m iris.infrastructure._check_native_tool_hermes_disabled` all passed. The last check verifies absorbed calls cannot fall back to the original registry.
- Active Owned Python import probe (`engine_python(EngineHome(product_agent_home()))`, `-I`) exited 0 and resolved both CLI names inside the selected `iris-agent.slot-*`; their package paths matched. Local state showed both product and Reference Homes exist, but only the product slot was selected. This was read-only.
- `scripts/build_iris_setup.ps1` includes vendor core/runtime, integrations, root licenses and third-party notices; `installer/iris.iss` includes payload. The bundled core has `LICENSE`, `PROVENANCE.md`, and `SOURCE_MANIFEST.json`.

This pass did not build a fresh installer, exercise recovery on a clean machine, or run a new model turn after the selected-home sync fix. Those remain end-to-end verification limits, not grounds for deleting compatibility modules. No Reference Home contents were changed.
