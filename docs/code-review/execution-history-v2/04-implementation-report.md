# Implementation report

## Phase 04 — safe local viewing

The existing Wiki view displays execution previews as plaintext, with no HTML image loading or original-file pane. A read-only dialog loads one event at a time and displays 8,192-character pages. Preview truncation does not alter the source event. Settings retain OFF/30 days/500 runs and add a 2,000 MB default capacity. The view reports usage and recording failures. Wiki updates are coalesced to at most once per second per run, plus terminal flush.

The storage-setting contract was added before the control; the detail-page contract checks the end marker of a 100,010-character payload. Focused/UI/core/settings/Wiki checks: 87 passed. After fixing quadratic email-pattern scanning, the detail check took about 0.3 seconds instead of 22 seconds on this host.

## Phase 05 — lifecycle and compatibility

Tests first exposed omitted Wiki capacity accounting and redirected preview paths. Capacity now includes the index, artifacts, temporary files and managed Wiki previews, excluding the separate Benchmark namespace. Managed Wiki paths reject traversal, symlinks and Windows junctions. Active records and V1 originals are excluded from automatic retention. Explicit deletion records a durable deleting state before removing files and events, retaining a tombstone against delayed events. Dead-owner recovery marks runs interrupted; unreferenced artifact files are removed under a write transaction.

The phase gate passed 59 tests; one real symlink check was skipped because the Windows host disallowed symlink creation. An injected symlink-path regression passed. Recording OFF during a run blocks subsequent payloads while preserving terminal status. Queue overflow produces explicit incomplete status, and a terminal update has independent admission. No user files, real DBs or real Wiki data were deleted.

## Phase 06 — regression and final audit

Required 1,999/2,000/2,001/10,000/100,000-character strings and 49/50/51/100-item lists are covered with English, Korean, emoji and nested JSON. Additional red-to-green checks cover escaped JSON partial retention, credential-bearing keys, opaque image data, failing recorder enablement, preserved capture redaction metadata, explicit version/identity fields, cumulative run-limit metadata, cross-run corrupt references, deletion failure UI, all-pages deletion, pre-start retention and legacy compaction isolation.

Actual installed Core execution is exercised against a scripted localhost HTTP server. Chat/Gateway use the same observed engine; Routine tests exercise its real direct-client call path with mocked HTTP transport. Tests compare outbound request bodies with recording OFF/ON, and both streaming/non-streaming transport wrappers continue with unchanged inputs when the recorder fails. Routine usage preserves unavailable counts as null.

The first broad regression run returned 146 passed and one obsolete Benchmark-to-context assertion. The corresponding isolation contract and legacy regression now pass. No inference settings, model configuration, vendored Core files or Wave 1.9 implementation files were modified. The final aggregate verification and limitations are recorded in `05-test-results.md` and `07-final-verdict.md`.
