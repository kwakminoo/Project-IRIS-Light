# Test results — 2026-12-02

## Final aggregate

**270 passed, 2 skipped in 176.30 seconds.** No failing tests remain in the selected regression set. All execution-store deletion/write tests used temporary directories and synthetic data. Provider integration used deterministic localhost HTTP servers with the installed Core interpreter; no GPU inference, external Provider call or official benchmark run was performed.

Reproduction from the repository root (PowerShell):

```powershell
$suite = @(
  'tests/test_execution_store_v2.py',
  'tests/test_execution_history_v2.py',
  'tests/test_execution_capture_v2.py',
  'tests/test_execution_history_ui_v2.py',
  'tests/test_execution_management_v2.py',
  'tests/test_execution_history.py',
  'tests/test_gateway_execution_history.py',
  'tests/test_routine_execution_history.py',
  'tests/test_iris_engine_runtime.py',
  'tests/test_iris_engine_turn_pipe.py',
  'tests/test_iris_engine_types.py',
  'tests/test_wave18_hotfix2_provider_e2e.py',
  'tests/test_wave18_hotfix3_phase02.py',
  'tests/test_wave18_hotfix3_phase03.py',
  'tests/test_wave18_hotfix3_final_patch_phase01.py',
  'tests/test_wave18_hotfix3_final_patch_phase02.py',
  'tests/test_wave18_hotfix3_final_patch_phase03.py',
  'tests/test_wave19_benchmark_core.py',
  'tests/test_wave19_benchmark_adapters.py',
  'tests/test_wave19_benchmark_provider.py',
  'tests/test_wave19_native_driver.py',
  'tests/test_iris_owned_core_release.py',
  'tests/test_history_failover_settings.py',
  'tests/test_settings_section_visibility.py',
  'tests/test_wiki_history_rag.py',
  'tests/test_openai_compat_headers.py',
  'tests/test_ollama_stream_limits.py',
  'tests/test_ollama_cleanup_shutdown.py',
  'tests/test_routine_wake_and_ui.py',
  'tests/test_wave17_native_gateway.py',
  'tests/test_wave18_mcp_gateway_extension.py'
)
& .\.venv\Scripts\python.exe -m pytest @suite -q -rs
```

Skip-reason follow-up: management/native Gateway/MCP Gateway subset returned **24 passed, 2 skipped in 4.76 seconds**. These are overlapping checks, not an additional 24 unique successes.

| Skipped check | Reason and evidence boundary |
| --- | --- |
| `test_wiki_symlink_cannot_redirect_writes` | Host does not permit symlink creation. Injected redirected-path regression passes, but a real OS symlink attack is not claimed tested. |
| Wave 17 live Gateway test | `IRIS_WAVE17_LIVE` is not enabled; test requires installed Core plus local Ollama. The user explicitly excluded actual GPU inference. Scripted installed-Core integration did pass. |

## Coverage

| Requirement | Evidence |
| --- | --- |
| String/list boundaries | Every requested length and list count, including Korean/English/emoji and nested JSON; explicit JSON-escape truncation |
| Privacy | HF2-IND-PRIVACY-01, labels/unlabelled key formats, sensitive keys, JSON arguments, code/stdout, personal identifiers, reasoning blocks, opaque/unsupported data, cycle/inspection limits |
| Storage | Inline/artifact single source, GZIP roundtrip, hash/size/traversal/cross-run corruption checks, concurrent store instances, duplicate IDs, failed compression and quota exhaustion |
| Lifecycle | OFF without store creation, OFF mid-run, terminal update after queue exhaustion, active deletion without resurrection, retained failure state, dead owner and orphan recovery |
| Management | V1 sanitized read without modifying originals, active/V1 retention protection, age/count cleanup, quota including Wiki, pre-start reclamation, all-pages deletion |
| Surfaces | Chat/engine transport capture, Gateway lifecycle/approval/tool tests, Routine real client paths with mocked HTTP, exact observed usage and null unknown counts |
| UI | 2,000-character preview, end marker through paged read-only detail, length metadata, storage-setting roundtrip, sanitized deletion failure message |
| Isolation | Default Wiki read/list, explicit RAG indexing, legacy compaction isolation, separate Benchmark namespace and existing Wave 1.9 regressions |
| Noninterference | Same outbound payload with recording OFF/ON; observer failures preserve streaming/non-streaming calls; existing context/token-limit contracts pass |

`compileall -q` passed for all 17 changed/new production Python files. `git diff --check` passed; Git only reported normal LF/CRLF conversion notices. `git diff --name-only -- iris/benchmark vendor integrations` was empty.

The earlier broad run had one failed V1-era expectation that Benchmark execution metadata should be injected into compacted context. That expectation contradicted the approved isolation requirement. Its replacement asserts isolation while retaining the original conversation constraints and attachment references; a separate initially failing V1 regression verifies the same boundary. The final aggregate above includes both passing checks.

The live `scripts/run_core_smoke.ps1` bundle was not executed because it contacts the user's running control service and home configuration. Relevant core unit/contract checks, installed-Core scripted turns and Qt component checks were executed instead. Manual full-application visual inspection, power-loss fault injection and arbitrary third-party provider formats are not covered by these results.
