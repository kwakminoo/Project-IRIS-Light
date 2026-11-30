# Wave 1.8 Hotfix — Independent model comparison

Source manifest: `.tmp/wave18-hotfix-verification/rv-00/source-fingerprint.json`. All prompts and files used in this session were synthetic and isolated under `.tmp/wave18-hotfix-verification/`. Natural tool choice was `auto`; no forced-choice result is scored. This is a measured baseline, not a general model ranking.

## Product-connected attempts

| Cohort / task | Attempts | Final completion | First clean | Failure / scope |
|---|---:|---:|---:|---|
| Control, deterministic provider-boundary product E2E | 0 | UNVERIFIED | — | Existing unit/contract fixtures do not traverse the full model boundary to GUI/DB. |
| Local `gpt-oss:20b`, Native | 10 | 10 | 9 | One recovery-assisted completion; 2 unsuccessful read calls. |
| Local, MCP | 10 | 10 | 10 | Fixture approval; not a human GUI denial. |
| Local, Mixed | 10 | 10 | 9 | One recovery-assisted completion; 2 unsuccessful read calls. |
| Local, Todo GUI | 5 | 4 | 4 | First run invoked read-only `get_state` during creation, then again when requested; the harness required exactly one proof and stopped before completion. |
| Local, Clarify GUI | 5 | 5 | 5 | Actual question, GUI response and continuation. |
| Local, Delegate GUI | 5 | 3 | 3 | Runs 2 and 5 had `invalid_arguments` tool results; IRIS rejected them without a child result. |
| NVIDIA `nvidia/nemotron-3-ultra-550b-a55b`, Native Engine | 1 | 1 | 1 | Isolated IRIS Engine → Native file tool → Host Evidence. |
| NVIDIA Nemotron, Mixed Engine (corrected harness) | 2 | 2 | 2 | Isolated IRIS Engine → Native file + MCP → Host Evidence. Small sample. |
| NVIDIA `openai/gpt-oss-20b` | 0 | BLOCKED | — | ID absent from independently queried 30-model NVIDIA catalog. No substitution. |

The existing live runner calls later independent attempts `recovery_passes`; that field is **not** an in-attempt recovery metric. The table treats each process as a separate attempt. Native and Mixed in-attempt recovery counts are 1 each from actual failed tool calls followed by successful work.

Local latency medians: Native 8.67 s, MCP 10.28 s, Mixed 13.04 s; GUI Todo 153.83 s, Clarify 86.6 s, Delegate 90.44 s. These workloads differ, so latency is not cross-task comparable. Raw results and computed denominators: `.tmp/wave18-hotfix-verification/rv-02/local-metrics.json`.

## NVIDIA preflight and harness history

The user authorized the NVIDIA **free endpoint only**. NVIDIA's catalog labeled the F model available. Direct provider probes returned HTTP 200 for listing, chat, `auto` tool call, tool-result follow-up and stream. The stream ended with `finish_reason=stop` and the expected synthetic text. Provider probe evidence: `rv-02/nemotron-preflight.json`; catalog recheck: `rv-02/catalog-recheck.json`.

Four earlier F Mixed attempts ended `COMPLETION_UNVERIFIED` despite successful file and MCP tool calls. Independent instrumentation showed the new harness put a **relative** path in the prompt while the tool returned an absolute path; IRIS correctly refused to match them. The harness was changed to `OUT.resolve()`, matching the existing local validator, and two subsequent F Mixed attempts passed. The four failures remain in `nemotron-engine-mixed*` evidence and are classified **TEST_HARNESS_DEFECT**, not model or product defects. The harness initially returned process exit 0 for a failed result; its final version returns exit 1 on FAIL.

## Limits and classification

The local model completed normal Native/MCP/Mixed and basic Todo/Clarify/Delegate work. Todo and Delegate failures are retained. A `MODEL_LIMITATION` transfer requires all six frozen conditions; provider-boundary deterministic product E2E, full prompt/schema/trace analysis and supported-model matched evidence are incomplete for those exact failure tasks. Classification remains **UNRESOLVED**. No F Todo/Clarify/Delegate or GUI comparison, Shell ×10, matched-context F context, or token/context usage baseline was completed. F's small successful sample cannot certify its overall reliability.
