# Context architecture before Phase 02

Baseline captured 2026-12-02 KST before production edits. HEAD `c75b75c`; this is a dirty workspace including Phase 01, execution-history V2 and concurrent document work. `pre-existing-status.txt` and `.tmp/iris-benchmark/phase02-before/` preserve the starting state. Historical Wave 1.9 results were not rewritten.

GUI/IDE transcript → `IrisAgentTurnWorker` (scoped Memory recall) → `StatelessTurn` → host Engine immutable action snapshot → installed Core Sidecar → `_build_api_kwargs` budget wrapper → actual provider transport. Native results return through the host, so execution authorization and completion evidence remain outside the model.

The installed Core is `~/.iris-light/agent/iris-agent.slot-fe0b0ccff366459b`; vendor source is `vendor/iris-agent-core`. The product intercepts its prompt builder and native dispatch; installed Core/vendor are unchanged in this phase. Core's built-in tool-result spillover already exists, but exposes filesystem paths rather than a host-authorized session Artifact API.

The shared tool assembler changed behavior above 16,384: a larger ambient set and a deferred catalog listing were injected. Ordinary Ollama Sidecar already capped **tool selection's** window to 8,192, independent of the actual 131,072 allocation. Therefore the 128K assembler case describes a real callable branch (including benchmark routes), not the ordinary GUI's baseline payload. Even the compact branch eagerly included file/PDF/terminal tools for general questions.

The actual ordinary Core baseline request used 1,075 provider input tokens and 58 generated tokens; its rough component estimate was system 491, history/request 23, schemas 877. The ten synthetic selection cases also have exact runner-tokenizer counts of serialized schemas in `context-cost-before.json`. JSON serialization token counts are not the same as rendered Harmony request usage.

The product already disables Core memory injection, uses scoped product Memory, and builds a short identity/policy/project prompt. The large legacy MEMORY nudge and installation Setup Protocol are not continuously injected by this local Sidecar path. No need to redesign those setup files.

Two loss risks remained: `_prune_request_history` silently removed old user/assistant pairs; `_compact_prior_tool_results` discarded tool content and instructed a rerun. Execution-history V2 already preserved sanitized full events with a 2,000-character UI preview, but had no model-facing scoped re-query route.
