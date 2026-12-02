# Artifact store contract

## Storage and policy

The host uses `<EngineHome>/result-store/user/` and a separate `benchmark/` sibling. For the normal installation this is under `~/.iris-light/agent`; synthetic tests use isolated temporary Engine homes. Existing user history databases and Wiki files are not migrated. `ExecutionStore` supplies SQLite indexing, bounded inline JSON or atomic GZIP files, SHA256 verification and deletion. No external database or new dependency.

An Artifact ID is a random 32-character hexadecimal ID. SQLite records the owning scope hash (session, workspace, principal), source execution/call/action, status/exit code, original/stored byte sizes and SHA256, creation time and privacy status. Actual storage references stay inside the store; the model receives an ID, never an arbitrary readable filesystem path. Access requires the same host scope **and** a current grant for the source action. Unknown, expired and unauthorized IDs share an unavailable error.

Retention is seven days; expired records are removed on subsequent saves. Expired reads are denied even before cleanup. Capacity is 256 MiB per namespace, including index/metadata; when full, refuse new storage and preserve the original transport result. Existing `ExecutionStore.delete(id)` removes a record/payload and keeps a small replay tombstone. No background sweeper or automatic deletion of chat/Wiki/user history was introduced. Tombstones count against capacity. Cleanup of this cache is independent of the user-controlled 30-day execution-history setting.

Existing execution privacy sanitation remains authoritative: secrets, private reasoning and sensitive text are withheld; the 1 MiB per-field / 4 MiB event ceilings remain. `storage_status` distinguishes complete, redacted, truncated and omitted. `original_sha256` and stored `sha256` differ when sanitation changes content. Exact byte/hash roundtrip is promised only for the complete canonical JSON projection. This is not a private raw-output vault. A source tool's own truncated tail cannot be recovered by this store.

## Model projection and query

Small native results retain their old envelope. Long results preserve top-level success/error/status, exit code when available, a 2,000-character preview, byte sizes, privacy status, ID and retrieval hint. Host evidence sees the full original result; optional V2 history captures it with the reference. UI history previews remain bounded.

`artifact_read` arguments:

| Field | Contract |
|---|---|
| artifact_id | Required 32 hex characters |
| operation | metadata (default), read, search |
| field | JSON pointer, e.g. `/data/stdout`, `/data/content`; empty means pretty-printed whole result |
| start_line | 1-based, default 1 |
| line_count | 1–100, default 100 |
| column | Character offset within selected lines, default 0; continue long lines with next_column |
| query | Literal case-insensitive substring for search, max 200 characters |

Reads return at most 8,000 characters. Search returns bounded numbered match excerpts and a next_line cursor. Responses include total size/lines, privacy status, SHA256, truncated flag, source references and `untrusted: true`. No regex execution, source tool rerun, arbitrary path or caller-supplied session identity.

Successful envelope: `{ok:true, action:"artifact.read", status:"success", data:{artifact_id, text|matches, ...}}`. Errors: `{ok:false, action:"artifact.read", error_code:"artifact_unavailable", error:...}`; binding forgery retains the existing `tool_binding_error`. Missing/corrupt/expired output is not a reason to repeat a mutation. Re-execution requires a new valid user-authorized operation and the existing policy.

The CPU host/provider test executes a synthetic state-changing source once, intentionally fails an ID lookup, retrieves the saved error through the real installed Core, and finishes successfully. Tamper, cross-session/workspace/principal, original-action revocation, path-like IDs, quota, expiry, JSON, long-line continuation and storage-failure fallback are covered.
