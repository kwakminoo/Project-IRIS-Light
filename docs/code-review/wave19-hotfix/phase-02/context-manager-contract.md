# Context manager contract

- Model maximum, request configuration, observed `/api/ps` allocation, Core effective context and input budget remain distinct. An unloaded model is not advertised as an allocated 128K runner.
- The selected dedicated server contract remains GPT-OSS 20B / MXFP4 / Q8 KV / 131,072 / Parallel 1 / MaxLoadedModels 1 / High / Flash Attention / EAGER / no cloud. No weight, global configuration or other-model KV change.
- Ordinary output reserve 8,192 and safety 4,096 leave 118,784 tokens for the entire input. Benchmark reserve 16,384 leaves 110,592. Schemas consume that budget too.
- Provider boundary uses the existing rough estimator conservatively. Provider usage is actual whole-request token usage; no byte/character counter is labeled a tokenizer.
- Selection is based on request relevance and immutable allowed bindings, independent of window size. Window size may still restrict the serialized schema budget.
- Preserve system/current user/constraints, call-result pairing and last tool evidence. Retrieve saved results by ID; do not re-execute mutations to recover output.
- GPT-OSS uses the product's recoverable result/attachment compaction. Disable the Core auxiliary semantic compressor so it cannot silently replace constraints. Existing GUI full-source compaction preserves original message-ID references; if a safe reduction is impossible, reject overflow.
- Memory/Wiki are untrusted background. Current instructions have priority; permissions, approvals and completion verification are host decisions.
- `cached_tokens` is observed when available, otherwise null. A cache hit does not subtract tokens from the context budget.
