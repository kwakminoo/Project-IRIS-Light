# V2 storage contract

The app DB stays unchanged. `execution-store/execution_index.db` indexes V2 runs/events; small sanitized JSON is inline and payloads over 64KiB live only in `artifacts/<execution>/<event-digest>.json.gz`. Wiki is a derived preview, not another source of truth. Benchmark uses a separate namespace and does not produce ordinary Wiki notes.

The dedicated store uses SQLite transactions, unique event IDs and per-run sequences. GZIP is completed and fsynced to a temporary file, atomically renamed, then referenced by the index transaction. A failed DB commit can leave an orphan; recovery removes files without committed references while holding the writer transaction. Readers bound decompression and verify the SHA-256 of sanitized JSON. Invalid references, corruption and missing files become explicit unavailable states.

Run/event contracts retain lifecycle, identity, source, timestamps and schema version. `training_eligible` is constrained to false. Privacy metadata records original/stored lengths and units, redaction, truncation and omission reasons. Unknown model versions/token usage stay unknown. Hashes describe stored sanitized content, never secret original inputs.

Initial budgets: field 1MiB, event 4MiB, run payload total 64MiB; inspection 8MiB/depth 32; storage default 2GB. A reserve supports small lifecycle updates and explicit failure reporting. Storage fullness must also reject small events; deleting SQLite rows is not assumed to shrink physical files immediately.

## Consumer contract (schema 2)

| Record | Fields and meaning |
| --- | --- |
| Run identity | `execution_id`, `conversation_id`, `session_id`; source is Chat, Gateway, Routine or isolated Benchmark |
| Run lifecycle | UTC `started_at` / `finished_at`, `running`, `success`, `failed`, `cancelled`, `interrupted`, `deleting`, `deleted`; owner PID and creation time support recovery |
| Version | `schema_version=2`, `code_version=iris.__version__`; `code_revision` and `model_version` are null because they are not observed |
| Event identity | Unique `event_id`; transactional `seq` and read alias `event_sequence`; `type` and alias `event_type`; UTC `created_at` |
| Event associations | `request_id`, `tool_call_id`, `tool_name` projected from sanitized payload; absent observations are null |
| Model input | `payload` contains the sanitized provider arguments; `capture_stage` differentiates transport arguments and direct HTTP body; Sidecar `model_request_id` links to its model-call ledger and `request_id` identifies the capture attempt |
| Model output | Visible response text/tool calls only; internal reasoning is excluded; associated request ID when observable |
| Usage | Sidecar `model_call` keeps observed input/generated/reasoning counts; Routine `model_usage` keeps exact available input/output integers, null for absent counts, and null request association when unavailable |
| Privacy | `storage_status`, `masked`, `truncated`, `omission_reason`, `fields`, `field_metadata_limit_reached`; capture metadata remains nested and its incompleteness is propagated |
| Storage | Exactly one full payload: inline JSON or `artifact_ref`; `sha256` covers serialized sanitized UTF-8 JSON, `stored_bytes` covers the uncompressed payload, a 2,000-character derived preview is metadata |
| Training | All new run/event reads expose `training_eligible=false`; the run DB column rejects true; no export, upload or training pipeline exists |

Per-field string lengths count Unicode characters; container lengths count items. Top-level stored length counts serialized UTF-8 bytes. Aggregate original length remains null when not measured; it is not reconstructed by serializing unsafe input. Metadata tracks at most 256 field paths and explicitly reports that ceiling. JSON escaping participates in the event budget; fully inspected strings keep a valid Unicode prefix. A cumulative run limit produces an explicit omitted event instead of retaining its body or preview.

The write queue admits at most 64 ordinary tasks; terminal lifecycle updates have independent admission. Sanitization happens before queueing. SQLite uses short transactions and a 250 ms busy timeout. Start waits at most one second, queues an interrupted terminal cleanup if it times out, and does not block the agent indefinitely. Queue, quota and I/O errors are persisted as run incompleteness when the index remains writable and exposed in UI otherwise.

An index reference must belong to its own run. Artifact and Wiki paths reject traversal and redirected symlink/junction components. GZIP expansion is bounded to 4MiB and checked against SHA-256 before JSON parsing. SQLite metadata, artifacts, temporary files and previews all participate in the physical storage budget. Benchmark has a distinct subdirectory; V1 physical files and the application DB are not part of reclaimable V2 capacity.

## Phase 02 verification

The new store contract first failed with the missing module. After implementation, artifact roundtrip/reopen, single-copy storage, duplicate delivery, concurrent sequence assignment, terminal state, compression failure and corrupt artifact reporting passed. Combined focused/core suite: **44 passed**. Only synthetic payloads and temporary stores were used; V2 is not yet connected to real recording in this phase.
