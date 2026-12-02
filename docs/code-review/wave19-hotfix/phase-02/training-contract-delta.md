# IRIS-Model contract handoff

No IRIS-Model files, datasets or weights were modified. No QLoRA/QAT/merge, benchmark-to-training conversion, or hidden reasoning export. These are independent synthetic fixtures and runtime compatibility records; all result-store records default permanently to `training_eligible:false`.

The generated manifest lists every native name/schema, current dirty-tree HEAD and source SHA256. All 132 pre-existing names and parameter schemas remain. `content_extract` gains PDF/document wording in its description. The existing bridge contracts `tool_search(queries, limit)`, `tool_describe(names)`, `tool_call(calls)` are unchanged. No contract is retired by this phase.

One new native name: `artifact_read`, a read-only interface to host-scoped saved results. It is necessary because existing file tools cannot safely translate an arbitrary stored-result path into session ownership and original-action grants. Its schema and return/error envelope are documented in `artifact-store-contract.md`.

Normal flow: use an eager schema when relevant; otherwise search capabilities, describe exact names, then invoke native name or the existing tool_call wrapper. The immutable snapshot and host policy remain authoritative. Large outputs may now provide `artifact_id`, preview, privacy status and retrieval instructions instead of full data. Fetch required saved lines; do not repeat a state-changing tool just to see its earlier result. An expired/missing result does not authorize a rerun.

Independent example:

```json
{"name":"artifact_read","arguments":{"artifact_id":"0123456789abcdef0123456789abcdef","operation":"search","field":"/data/stdout","query":"ERROR","start_line":1,"line_count":20}}
```

The ID is illustrative; real IDs are minted by the host. No session, principal, path or approval token is supplied by the model. Success requires actual returned evidence; Todo completion still needs a host-minted evidence token. Schema/binding/access errors must be handled as errors, not completion.

Existing datasets for unchanged native calls need not be rebuilt. New optional examples are appropriate for Artifact previews, metadata/range/search, missing/expired results, correct query bounds, and recovery without duplicate writes. Selection-policy changes and cache telemetry alone do not require new function-call labels. Full GPU task success is a separate release gate; no training-quality claim is inferred from CPU tests.
