# Stage 03 — Hermes essential parity

Date: 2026-12-01 KST. **PARTIAL, no parity promotion.** Reused `docs/code-review/wave18-hermes-capability-inventory.md` and `docs/code-review/wave18-hermes-parity-matrix.csv`; the CSV still has **202 classified rows** (R16/T41/X31/D9/P105) and baseline evidence states **5 PASS / 13 PARTIAL / 184 UNVERIFIED**. Dispositions remain KEEP2, INTEGRATE24, EXTEND1, REPLACE13, ISOLATE3, DEFER-W2 82, DEFER-W3 3, UNVERIFIED74. No attempt was made to implement all 202 or to promote a row based only on static mapping.

`Hermes capability → IRIS implementation → actual caller → verification evidence → Stage 03 status` for the Wave 1.8 product scope:

| Hermes capability (matrix ID) | IRIS implementation and actual caller | Current evidence | Status |
| --- | --- | --- | --- |
| Turn/provider/context/stream/cancel/recovery/sessions (R01–R09) | GUI/Gateway → `Engine.run_turn` → Owned Core; IRIS conversations DB owns sessions. | FPR local hello/Shell; Stage 01 Provider-boundary E2E; Stage 02 GUI/lifecycle. Full context boundary and error matrix remain open. | PARTIAL |
| Runtime independence (R01, D01–D02) | GUI/Gateway → Speak bindings → IRIS policy/dispatcher; Hermes original dispatcher guarded. | FPR `c01–c04`, `c09`, actual local turns; default path does not need `:8642`. | PARTIAL |
| Native Tool and code/process/project (T03, T23, X06–X08) | Model binding/IDE Companion → `shell.run`, `chat.exec_python`, `process.manage`, `project.*`. | FPR Shell/process contracts; actual isolated IDE 9/9 actions but close abort. | PARTIAL; IDE lifecycle FAIL |
| Memory and session search (T20–T21) | GUI model tools → `memory.*`, `chat.search_past` → IRIS SQLite. | Stage 02 Memory 10/10 live lifecycle; current core regression. | PARTIAL |
| Skill (T11–T13, D05) | GUI model tools → `skill.list/view/manage` → Skill Store. | Stage 02 create/update/delete/reuse 13/13; exact grounded live Skill answer; historical matrix PASS. | PASS for tested owned paths |
| Todo (T19) | GUI model binding → `todo.manage` → owned ledger. | Stage 02 live item persistence; historical intermediate-state misses remain. | PARTIAL for current overall gate |
| Clarify (T22) | GUI model binding → `clarify.manage` → user response state. | Stage 02 local/cloud attempts and current core regression. | PARTIAL |
| Delegate (T24) | GUI model binding → `delegate.manage` → Child Engine/host. | Stage 02 10/10 live lifecycle after drain fix; historical aggregate gap unresolved. | PARTIAL |
| Routine (T25) | GUI model binding → `routine.manage`/`routine.run` → Routine Worker. | Stage 02 actual run 10/10 clean exits after fix, only 6/10 exact task result. | PARTIAL |
| Gateway (D07) | Control HTTP → `NativeGateway` → owned Engine/session store. | Stage 03 local Gateway MCP/restart probes; token/revoke contracts. | PARTIAL |
| MCP and connections (T41) | Model/Gateway → `NativeMCPManager`; `connections.status` reports configured state. | Stage 03 STDIO, streamable HTTP, SSE, config invalidation and timeout; external service unrun. | PARTIAL |
| Permission and approval (R15) | Model/Control → `ExecutionContext`, ActionRegistry and approval ledger. | FPR GUI process approve+deny; Gateway scoped bearer and MCP binding invalidation; human IDE/MCP pairs unrun. | PARTIAL |
| Extension lifecycle (D05, D07–D08) | GUI Skill/MCP dialogs, native Gateway webhook and legacy Control sync. | Stage 02 Skill lifecycle; Stage 03 MCP registration/disable/remove and webhook contracts; legacy hooks unresolved. | PARTIAL |
| Vision, TTS and documents (T09, T18) | GUI/model → `vision.analyze_attachment`, `voice.synthesize/play/tts_status`, PDF/attachment paths. | Stage 03 media 137 pass; OCR and synthetic WAV contract, no live Vision/playback. | PARTIAL |
| Setup/update/rollback (R16) | Installer/Setup → `iris_agent_install.py` → pinned owned slot. | Current-source installer manifest/PIN built; FPR Owned engine lifecycle PASS; clean OS unrun. | BLOCKED for installed parity |

## Seven inherited W18 investigation rows

These remain **Wave 1.8 investigation obligations**; none was silently reclassified as optional. The historical `UNVERIFIED` disposition is not a PASS. `iris/infrastructure/_check_absorbed_tool_wire.py` deliberately removes Hermes `browser_cdp`, `browser_dialog`, and `browser_vault` names from the owned model registry; `browser.invoke` is the current IRIS browser caller, but exact CDP/dialog/vault equivalence was not demonstrated.

| ID | Caller and implementation finding | Evidence / required closure | Status |
| --- | --- | --- | --- |
| T15 browser_cdp | IRIS browser action path is `browser.invoke` → `BrowserSession.execute`; no live caller of original Hermes `browser_cdp` name. | FPR Browser GUI proves navigation, not CDP capability. Specify required IRIS operation and run it or record a contract-approved scope decision. | UNVERIFIED |
| T16 browser_dialog | Same browser caller; original Hermes name is disabled. | Sensitive browser approval exists in code; actual dialog accept/deny was not run. | UNVERIFIED |
| T17 browser_vault | `browser.*` current surface; original Hermes name disabled. | Credential/vault equivalence and trust boundary untested; no real secrets used. | UNVERIFIED |
| X06 desktop_project | `project.*` from IDE Companion is an actual caller. | Supplemental 9/9 Product Control functions; `0xC0000409` close failure and human decision gap prevent certification. | PARTIAL / lifecycle FAIL |
| X07 read_terminal | `process.manage` exposes `read_output` by run ID, called through model/Control. | FPR execution-runtime contract passes; actual IDE terminal run log exists. Exact upstream semantics and live model caller remain open. | PARTIAL |
| X08 close_terminal | `process.manage` exposes `cancel` by owned run ID. | FPR execution-runtime cancel contract passes; IDE terminal close/recovery scenario unrun. | PARTIAL |
| D08 Hooks | `iris_agent_control_sync.py` serves a legacy compatibility/diagnostic path; default product uses Native Gateway and Control. | No active default-product Hermes hook caller was found in this stage; external hook activation and removal safety remain unverified. | UNVERIFIED |

The existing DEFER-W2/W3 rows retain their documented future-wave reasons and activation dependencies in the matrix (for example, generation, computer use, trajectory/batch research). They are not substituted for mandatory W18 work. The seven investigation rows remain open until behavioral evidence or an explicitly approved contract disposition closes them.
