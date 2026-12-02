# Execution History V2 — current architecture

Baseline: `c75b75c` (`wave1.8_bench`), clean working tree at implementation start on 2026-12-02. Wave 1.9 files already belong to this baseline and must remain intact.

V1 `ExecutionHistory.start/event/finish` writes execution tables in the application DB, then rewrites the entire Wiki note per event. `_safe` truncates strings at 2,000 characters and lists at 50 items before DB insertion. There is no original length or omission metadata, so V1 alone cannot recover lost data or prove completeness.

Chat starts recording in `main_window`, binds the runtime recorder in `iris_agent_workers`, and records a metadata-only model request. Runtime records tool calls/results and model-call metadata received from the Sidecar. Gateway uses the same runtime with its own approvals and execution lifecycle. Routine uses a separate direct client and currently records its prepared messages before that call. Benchmark has both a V1 exception and a separate Wave 1.9 ledger; neither may leak into ordinary history.

The existing filter suppresses content/body/command/stdout/stderr and reasoning fields. Its text patterns do not detect an unlabelled API key (HF2-IND-PRIVACY-01). Wiki default listing/read excludes execution notes, but the UI explicitly opens them; legacy plaintext needs a safe read projection. Existing pruning can remove active runs, while `finish` depends on successful final-event recording.

Chat/Gateway input capture must happen after Ollama compression, outbound sanitation, middleware and Provider preflight. Routine requires its own direct-client boundary. Lifecycle hooks are disabled in safe-worker mode; recording must not relax that isolation. Core reasoning has typed blocks, multiple carrier keys and inline tags, not only a `reasoning` key.

## Phase 01 evidence

- Three new synthetic regressions were run red: long Unicode text, 100-item list, unlabelled synthetic API key. They are temporarily strict expected failures until Phase 03, not passing implementation evidence.
- Existing focused suite: **40 passed** (execution history, Gateway, Routine, Wiki/RAG, settings service).
- No real user DB, Wiki data, GPU inference or official benchmark was used.

## Boundaries

New execution records will have a separate SQLite/GZIP source of truth. Existing app DB/settings and V1 records remain. V1 originals are not automatically rewritten, so outside applications may still expose old plaintext. SDK internals and server-side tokenization are not observable and must not be invented.
