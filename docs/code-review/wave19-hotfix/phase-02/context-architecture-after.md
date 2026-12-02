# Context architecture after Phase 02

The existing loop remains: model chooses → immutable host snapshot validates identity/action/schema → existing approval/policy and native execution → host verifies result → model sees evidence. No new agent framework or cache server.

The active context contains identity and essential runtime policy, the current request and preserved constraints, recent/active transcript, request-related schemas plus discovery, relevant memory/documents, and bounded tool previews. Whole registries, full sanitized tool results, original chats, Todo state, Wiki and documents remain outside it.

Native result >2,000 characters → existing `ExecutionStore` saves its privacy-safe projection and SHA256 → host emits status + preview + Artifact ID. `artifact_read` performs metadata/range/literal search on the saved result, scoped to host session/workspace/principal and the original action's current grant. It never invokes the source action. Original host completion evidence and optional user history capture receive the full result plus reference.

Missing storage, quota/SQLite failure, privacy omission and corruption are not reported as successful full preservation. Storage failure leaves the full original return in the model pipeline, where the input gate can refuse it. Small outputs retain their old shape.

Old result compaction only shrinks recoverable Artifact previews. Unreferenced results and prior user constraints remain. If the remaining context cannot fit, the request is blocked before inference. This deliberately bounds capability: it is not an unlimited lossless semantic summarizer.

Core memory duplication remains disabled. Product Memory's bounded relevant recall, Wiki tools, conversation source references and the existing Todo/evidence ledger are reused. A short continuation selects tools from recent user requests, never from an assistant's embedded instructions or retrieved-memory wrapper.

Backend prefix caching still operates: the pinned `llm/llama_server.go` sends `cache_prompt: true`; runner logs show cached `n_tokens`, and the actual provider supplies `prompt_tokens_details.cached_tokens`. Stable tool ordering is preserved for identical input. Cache reuse saves prefill work, not context capacity. No new caching subsystem was added.
