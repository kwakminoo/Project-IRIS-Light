# Wave 1.8 Hotfix — Independent deterministic results

Source manifest: `.tmp/wave18-hotfix-verification/rv-00/source-fingerprint.json` (HEAD `fed0c882`, dirty tree). No implementation source was changed in RV.

## RV-01 result: PARTIAL

| Check | Result | Independent evidence | Limit |
|---|---:|---|---|
| Host evidence, Skill, lifecycle, tool surface and context focused pytest | 47 passed | `.tmp/wave18-hotfix-verification/rv-01/focused-pytest.log` | Host evidence tests inject sidecar stdout and mock the tool handler. They support L2/L3 contracts; they do not prove a provider-boundary product E2E. |
| FPR-13 contracts-only | 17 PASS / 8 UNVERIFIED / 0 FAIL | `rv-01/fpr13-contracts/results.json` | L4/L5/L6 remain outside this run. |

The focused tests cover successful and rejected host evidence, denied tools, cancellation, path escape, false completion, Skill view, compact tool surface, context budget and close cleanup. They do not cover the complete required Track A path across Native, MCP, Todo, Clarify, Delegate, Routine, Gateway and GUI/DB with a deterministic response injected **only** at the model boundary. No Track A product E2E PASS is claimed from these unit and contract checks.

Local-model and NVIDIA live turns are Track B evidence and cannot substitute for the missing Track A deterministic scenarios. Required Track A status remains **UNVERIFIED/PARTIAL**, so the fixed contract does not permit Wave 2 GO.
