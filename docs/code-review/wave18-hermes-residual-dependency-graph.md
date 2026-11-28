# Wave 1.8 Hermes residual dependency graph (W18-01/W18-06 input)

The graph separates the supported product route from compatibility and reference assets. A source import does not itself grant execution authority. The independent W18-06 call-site and packaging audit remains open; this is the pinned-source map used to start it.

```mermaid
flowchart TD
    UI[Desktop / IDE] --> Engine[IRIS Engine]
    Gateway[IRIS Native Gateway] --> Engine
    Engine --> Sidecar[InternalSidecar]
    Sidecar --> Core[Owned iris-agent-core agent loop / provider]
    Core --> Bridge[IRIS sidecar handle_function_call bridge]
    Bridge --> Binding[Speak binding snapshot]
    Binding --> Policy[IRIS ExecutionContext / approval]
    Policy --> Control[IRIS Control actions / Native MCP]
    Control --> Evidence[Host result and evidence]
    Core -. original registry dispatch guarded .-> Registry[Hermes registry / dispatcher]
    Setup[Setup / recovery / control sync] --> Vendor[vendor/iris-agent-core + lock + provenance]
    Vendor --> Core
    Setup -. explicit diagnostic opt-in .-> Legacy[iris_agent_gateway.py :8642]
    Ref[User Hermes Reference Home] -. reference only .-> Setup
    Sync[iris_agent_control_sync.py] --> Compat[integrations/hermes-skills and hermes-soul]
    Compat -. packaged / compatibility .-> Core
    Isolated[integrations/hermes-mcp / hermes-plugins] -. no default product route established .-> Setup
```

## Edges requiring closure

| Edge | Current source evidence | Intended treatment | W18-06 verification |
| --- | --- | --- | --- |
| Core `model_tools.handle_function_call` to IRIS bridge | `iris/engine/_sidecar_main.py:_install_iris_engine_tools` assigns IRIS dispatch and installs native binding snapshot. | KEEP Core loop; IRIS owns tool effects. | Exercise direct and deferred tool calls and reject original dispatch. |
| Core `tools.registry.dispatch` | `_sidecar_main.py:_guard_hermes_registry_dispatch` blocks it. | ISOLATE. | Confirm no dynamic import or plugin path bypasses guard. |
| Product `Engine` to external `:8642` | `iris/infrastructure/agent_runtime.py:ensure_iris_agent_runtime` still contains an explicit gateway branch; `iris/system/iris_agent_gateway.py` owns legacy port handling. | ISOLATE_DIAGNOSTIC. | Boot Desktop and Gateway with `:8642` unavailable and inspect spawned processes. |
| Setup to vendor source and lock | `vendor/iris-agent-runtime/PIN`; `vendor/iris-agent-core/SOURCE_MANIFEST.json`, `uv.lock`, MIT/provenance. | KEEP_CORE. | Rehash vendor and active slot; package regression. |
| Control sync to `integrations/hermes-skills` and `hermes-soul` | `iris/system/iris_agent_control_sync.py`; integration assets. | KEEP_COMPAT while callers remain. | Confirm only one writer and no independent tool dispatch. |
| `integrations/hermes-mcp` and `hermes-plugins` | Files exist; no default IRIS runtime call established here. | ISOLATE_DIAGNOSTIC / KEEP_REFERENCE pending caller audit. | Search static imports, dynamic import, subprocess, setup payload and recovery path before deletion. |
| User Reference checkout | `~/.iris-light/agent/hermes-agent` HEAD matches PIN, dirty worktree. | KEEP_REFERENCE; preserve user data. | Never mutate, reset or delete during Wave 1.8. |

Prior [FIG-29](fig-29-hermes-residual-dependency-audit-2026-11-26.md) classified these paths before physical deletion. Its PASS claims are historical; this graph does not renew them without W18-06 execution. No physical removal is justified by this inventory alone.
