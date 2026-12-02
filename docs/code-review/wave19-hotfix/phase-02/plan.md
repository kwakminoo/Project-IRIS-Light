# Phase 02 implementation stages

1. Supplemental runtime gate and immutable before evidence: current GPU/Windows/WSL, Phase 01 original output and backend logs, actual provider payload and tool schemas.
2. Request-related tool selection independent of context size: failing contracts, smallest shared selector change, CPU regressions and local-model turn.
3. Scoped result retrieval: reuse SQLite/GZIP ExecutionStore, bounded sanitized artifacts, host identity checks, metadata/range/search, fail-closed integrity, safe result compaction. Failing contracts precede implementation; mock host/provider and local model verify it.
4. Preserve conversation constraints and existing Todo state; prohibit destructive history pruning. Check persisted state and original transcript; compare costs and complete regression/smoke checks.
5. Contract manifest, source hashes, Wiki and final handoff with separate remaining-work audit. F16, stress, full benchmarks and training are NOT_RUN / Phase 03.

No existing benchmark artifact or user DB is migrated destructively. All synthetic evidence is separate from user storage and training data.
