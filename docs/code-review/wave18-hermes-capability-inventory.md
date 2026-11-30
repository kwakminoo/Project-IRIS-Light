# Wave 1.8 pinned Hermes capability inventory (W18-01)

## Source and method

The authority is upstream commit `a382af23f4c067d23463b5781958684c2cda82bc` from `vendor/iris-agent-runtime/PIN`. `vendor/iris-agent-core/SOURCE_MANIFEST.json` records the same revision. The local Reference checkout at `~/.iris-light/agent/hermes-agent` has that HEAD but is **dirty**: six tracked files are modified and `agent/tool_choice.py` is untracked. Pinned claims for those files used `git show HEAD:path`. The untracked file is not attributed to the PIN. This inventory does not treat the narrower vendor tree as all of upstream.

The first coverage contract failed: the prior 15-tool absorption list omits **26 of the 41** names in pinned `toolsets.py:_HERMES_CORE_TOOLS`. The omitted names include web, terminal, process, file, browser and **14 Kanban** actions (T26–T39 in pinned `_HERMES_CORE_TOOLS`; inventory prose previously said 15). The pinned tree also has optional `video`, `video_gen`, `x_search`, desktop, catalog, onboarding and platform-specific toolsets. `git ls-tree -r --name-only HEAD plugins` found **105 `plugin.yaml` manifests**. A manifest is a registration candidate, not evidence that a plugin is installed, enabled or callable. The [matrix](wave18-hermes-parity-matrix.csv) records 202 capability rows: 16 runtime/operation groups, 41 core tools, 31 optional tool names, 9 dynamic surfaces and 105 plugin manifests. It includes explicit UNVERIFIED rows rather than silently omitting optional paths.

The check was read-only; reproducible commands are `git -C "$env:USERPROFILE\.iris-light\agent\hermes-agent" show HEAD:toolsets.py` and `git -C "$env:USERPROFILE\.iris-light\agent\hermes-agent" ls-tree -r --name-only HEAD plugins`. IRIS call paths were compared with `iris/infrastructure/speak_capability.py:engine_tool_bindings`, `iris/engine/_sidecar_main.py:_install_iris_engine_tools`, `iris/ui/control_actions/action_catalog.json`, and the owning Control action modules. The matrix status reports **this wave's evidence**, not the highest claim in a prior Wave 1.7 document.

## Actual product ownership

Desktop, IDE and Native Gateway enter `iris/engine/runtime.py`; the Owned Core sidecar supplies the turn loop and provider access. `iris/engine/_sidecar_main.py` replaces `model_tools.handle_function_call` with the IRIS dispatch bridge and guards the original registry dispatcher. `iris/infrastructure/speak_capability.py` supplies canonical bindings; Control actions, ExecutionContext and approval own effects. Native MCP is managed by `iris/mcp/native_manager.py`. This is a shared runtime with two roles, not two independent tool authorities.

| Area | Upstream pinned path | IRIS path and present evidence | Decision |
| --- | --- | --- | --- |
| Turn loop, prompt, context, provider, recovery, stream | `run_agent.py`, `agent/turn_*.py`, `agent/provider_registry.py` | Owned Core through `iris/engine/_sidecar_main.py`; request/window and completion reliability remain open in [baseline](wave18-baseline.md). | KEEP and INTEGRATE |
| Tool registry, discovery and schema | `model_tools.py`, `tools/registry.py`, `tools/tool_search.py`, `toolsets.py` | IRIS Speak binding and `iris/engine/tool_surface.py`; original dispatcher guarded. Dynamic activation is not inferred from static lists. | ISOLATE original dispatch; INTEGRATE discovery |
| Terminal, processes, files, patch | `tools/terminal_tool.py`, `tools/process_registry.py`, `tools/file_tools.py` | `shell.run`, `process.manage`, `local.*`, `project.*`; GUI baseline reproduced missing Native calls and unexecuted Shell output. | REPLACE; W18-02 fix |
| Browser, web, MCP | `tools/browser_*`, `tools/web_tools.py`, `tools/mcp_tool*.py` | IRIS browser/web actions and Native MCP. Per-transport and approval tests are required. | INTEGRATE/REPLACE |
| Memory, skills, search | `tools/memory_tool.py`, `tools/skills_tool.py`, `tools/skill_manager_tool.py`, `tools/session_search_tool.py` | IRIS MemoryStore, Skill Store and past-chat search; product lifecycle parity not inherited without replay. | INTEGRATE |
| Todo, Clarify, Delegate | `tools/todo_tool.py`, `tools/clarify_tool.py`, `tools/delegate_tool.py` | `todo.manage`, `clarify.manage`, `delegate.manage`; domain contracts exist, complete L4/L5 paths remain unverified. | INTEGRATE in W18 |
| Cron, connections, gateway | `cron/`, `tools/cronjob_tools.py`, `tools/connectors/`, `gateway/` | IRIS Routine, `connections.status`, Native Gateway; connection status is not account management. | INTEGRATE/REPLACE in W18 |
| Voice, vision, image and video | `tools/tts_tool.py`, `tools/vision_tools.py`, `tools/image_generation_tool.py`, `tools/video_generation_tool.py` | Vision action exists. Product TTS authority is `voice.synthesize`, `voice.play`, `voice.tts_status` (alias `text_to_speech` → `voice.synthesize`); `image.status` remains status-only. Existing Voice Runtime supplies synthesis; no second Hermes TTS stack. | TTS INTEGRATE in W18; new generation DEFER-W2 |
| Computer use and code execution | `tools/computer_use_tool.py`, `tools/code_execution_tool.py` | `computer.surfaces` is status only; IRIS Shell/IDE are owned execution paths. | Computer use DEFER-W2; code REPLACE |
| Plugins, hooks, auth and CLI | `plugins/plugin_loader.py`, `gateway/hooks.py`, `hermes_cli/` | IRIS extensions and setup paths have narrower surface. Manifest and static CLI presence do not establish parity. | ISOLATE/UNVERIFIED; required owned paths W18 |
| Trajectory and batch research | `agent/trajectory.py`, `batch_runner.py`, `trajectory_compressor.py`, `evals/` | No product use established. | DEFER-W3 |

## Activation limits and audit follow-up

Pinned `toolsets.py:get_toolset` merges static lists with registry-registered tool names and aliases. `plugins/plugin_loader.py` and plugin manifests add possible registration paths. A platform bundle can be selected by session, config, service `check_fn`, credentials and optional dependencies. These gates were **not** executed across every plugin or CLI command in this stage. Each manifest row is therefore UNVERIFIED or explicitly deferred; it must not be read as product support. The 211 pinned `SKILL.md` paths and 27 platform adapter paths observed in the reference are content/adapter inventory counts, not active capability counts. The product does not claim parity with each skill or platform.

The source inventory closes the known 15-tool blind spot and identifies the remaining activation audit. It does **not** certify full Hermes feature parity. The Wave 1.8 required integration and explicit defer decisions are in [scope and disposition](wave18-scope-and-disposition.md); residual authority edges are in the [dependency graph](wave18-hermes-residual-dependency-graph.md).

## Hotfix Stage 05 note (2026-11-30)

Re-aggregation under `wave18-hotfix-parity-report.md` keeps disposition tallies unchanged and separates classification rate (1.0) from live parity rate (PASS only). Kanban core count in prose is **14**. TTS product authority is `voice.synthesize` / `voice.play` / `voice.tts_status`. Evidence links for required product paths live in the matrix `evidence_path` column and `.tmp/wave18-hotfix/05/`.
