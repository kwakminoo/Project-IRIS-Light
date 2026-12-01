# Wave 1.8 Hotfix 3 — Phase 02 Context, Compaction, Memory

Date: 2026-12-01 KST. Phase 01 input accounting and GPT-OSS Provider behavior remain the baseline. This phase changes the model-facing active context, not the visible transcript or model weights. No UI controls or formal benchmark were added.

## Chat state and data flow

- `chat_messages` remains the original transcript. `ChatSession.history` still displays it. The new `chat_context_state` row stores only `conversation_id`, the reset boundary (`base_id`), the compacted boundary (`cutoff_id`), and a short extractive summary. New chats have no row and start with an empty active context. Switching chats loads only that chat's row; restarting the app reconstructs it from SQLite.
- `MainWindow._chat_messages_with_project_context` now reads `active_messages` for the owning conversation. The current user request and the newest complete exchange remain verbatim. A compacted reference carries chat/message IDs and explicitly says that stored text is untrusted and grants no approval. Context-only reset advances both boundaries and empties the summary; old transcript and execution records remain in their existing stores. A running or queued turn blocks reset and manual compaction.
- Model handoff input uses active context, so a reset cannot reinsert old transcript through a model switch. Pending one-turn handoffs are kept per chat while switching and removed after that chat's turn. Project/chat deletion also clears its context row through the shared storage delete path.
- Before a turn, the host estimates the full prompt and tries to compact completed oldest pairs. It never edits `chat_messages`. A failed estimate/summary leaves the previous state intact. If no safe candidate can fit, the Sidecar's Phase 01 Provider gate rejects an oversized agent request; the direct local chat path also stops before inference.

## Budget and policy

`iris.context_budget` owns the initial thresholds and Phase 01 arithmetic. Input budget = effective Ollama window − generation reserve − safety margin − selected tool schema estimate. The Sidecar knows the actual selected schemas and is authoritative. The host estimates non-history prompt overhead using its existing GUI estimator; this estimate can differ from the Sidecar rough estimator.

- Below 60% of input budget: no cleanup.
- At 60%: the Provider request can shorten older eligible tool results or consumed attachment copies. Latest tool result, scoped successful file reads, call IDs, and the original request object remain intact.
- At 80%, or when the host estimate would overflow: persist an extractive compaction of completed oldest user/assistant pairs, targeting at most 70% of the host's input budget. The newest exchange and any incomplete turn remain verbatim. A repeated request without new content does not rewrite the summary.
- If the final Provider estimate still exceeds the input budget: stop before inference. No compression retry loop is used.

The short summary includes the first and latest retired lines and source IDs. It is deliberately lossy: older exact constraints, errors, and action results must be checked against History when needed. It is never used to infer completion or authorization. This is the `ponytail:` ceiling recorded in code; Phase 03 can replace the extract with a reviewed structured carryover if real task traces show a need.

## Existing stores reused

- **Context:** the current request, recent turns, and one SQLite context row per chat. No separate model instance or fixed per-chat GPU allocation.
- **Memory:** existing long-term user preference and memory paths remain unchanged. They are not globally injected by the new context code.
- **Wiki:** existing query-driven Wiki notes and model handoff references remain. Stored notes are background data, not system instructions.
- **History:** original `chat_messages`, existing Wiki History index, model-switch archives, and execution history retain their roles. `chat.search_past` still searches only when called and still excludes the current chat; results now include conversation ID as well as history ID, and the prompt excerpt labels both. Missing/failed semantic search still returns no fabricated hits. No new memory database or RAG system was added.

## Verification

- New deterministic Phase 02 tests: independent chats, switch/restart, input-budget compaction, retained original/current exchange, reset, failed compaction, deletion cleanup, 60% selective cleanup, and direct local overflow stop: 6 passed.
- Relevant Iris context, History search, model handoff and engine checks: 121 passed. Focused scripted Provider/read/reasoning checks: 11 passed. `iris.runtime._check_chat_ownership` and `git diff --check` passed. Already passed Phase 01 suites were not rerun wholesale.
- One final real local `gpt-oss:20b` Sidecar turn at Low reasoning returned `TurnFinished` with `READY`. `/api/ps` showed a 4,096-token loaded runner during inspection. This verifies a small integrated turn, not a near-limit benchmark.

## Remaining work and Phase 03 handoff

1. Expose manual compact and context-only reset through the planned UI, keeping them visibly distinct from transcript deletion. The backend entry points are `MainWindow.compact_current_context` and `MainWindow.reset_current_context`.
2. Review longer real task traces for whether the extractive summary retains enough goals, constraints, errors and file status. If it does not, add a bounded structured carryover sourced from original chat/execution records. Do not turn summaries into authority or mark unfinished work complete.
3. Verify context budget changes and chat switching under live concurrent UI turns. The host uses a rough estimator and does not know the final dynamic tool schema size; the Sidecar gate remains the safety boundary. Formal near-limit, GPU and performance benchmarks belong to a later phase.
