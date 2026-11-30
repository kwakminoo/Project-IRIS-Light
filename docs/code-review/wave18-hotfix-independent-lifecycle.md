# Wave 1.8 Hotfix — Independent lifecycle and product verification

Source manifest: `.tmp/wave18-hotfix-verification/rv-00/source-fingerprint.json`.

## RV-03 result: PARTIAL

| Scenario on current source | Functional result | Process result | Evidence |
|---|---|---|---|
| Isolated real MainWindow open/close, fresh process ×10 | Ready and timer-bearing window closed 10/10 | exit 0, 10/10 | `rv-03/product-close-exits.json` |
| Local GUI Memory CRUD | Save, new-session recall, update, settings list, delete, no recall after delete, Wiki unchanged: PASS 1/1 | exit 0 | `rv-03/gui-memory-01/gui-chat.json` |
| Local GUI Routine | Create/list/update/delete DB and tool results: PASS 1/1, with two rejected bad model arguments before successful calls | exit 0 | `rv-03/live/routine/attempt-01/` |
| Local GUI Delegate | Child work: 3/5 PASS; two invalid-argument failures safely rejected | PASS exits 0; failed assertions exit 1; no native AV/abort observed | `rv-02/live/delegate/` |
| Local GUI Mixed | Actual file + MCP read and grounded final answer: PASS 1/1 | exit 0 | `rv-03/gui-mixed-01/gui-chat.json` |
| Ollama context | Loaded `/api/ps` window 4096 after `/v1` calls with requested 8192 or no option | Normal response | `rv-03/context-probe.log` |

The required **10 fresh live processes each** for Memory, Routine and Delegate were not completed on this fingerprint. The ten MainWindow close runs are a separate workload and cannot be substituted. The earlier Stage 02 Memory 10/10 and Stage 06 GUI Mixed 2/2 remain historical evidence, not this RV's repeated proof. Native crash count in the observed RV runs was zero, but intermittent AV/abort closure and child/sidecar leak absence across the full interruption matrix remain **UNVERIFIED**.

Provider/context honesty is supported by the focused context tests and fresh `/api/ps` probe. Long input, overflow, unsupported streaming/vision and full product media/Voice/PDF/IDE/Browser scope were not independently completed. These remain separate from the observed successful GUI paths.
