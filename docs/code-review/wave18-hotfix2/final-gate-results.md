# Independent 15-Gate evaluation — current source

Date: 2026-12-01 KST. Track A = deterministic product correctness, B = live-model work, C = environment/infrastructure. `PARTIAL`, `UNVERIFIED`, and `BLOCKED` do not satisfy PASS. Source is [the Stage 04 fingerprint](final-source-fingerprint.json), matching Stage 03's 1,031 inputs. Evidence details and raw-log paths are in [independent verification](final-independent-verification.md). The inherited gate names and conditions are unchanged.

| Gate | A | B | C | Overall | Current independent basis and missing condition | Wave 2 / Release |
| --- | --- | --- | --- | --- | --- | --- |
| 01 Product Execution / Context | PARTIAL | PARTIAL | PARTIAL | **PARTIAL** | Provider-boundary normal/negative cases and live tools pass; actual GUI/DB E2E and near-limit usable context unproven (loaded safe budget 4,096). | Block / Block |
| 02 Runtime Independence | PARTIAL | PASS sampled | PARTIAL | **PARTIAL** | FPR Owned/runtime guards and L/F tool paths pass; exhaustive external-Hermes absence and packaged process matrix unrun. | Review / Block |
| 03 Memory | PARTIAL | PASS sampled 1/1; historical 10/10 | PARTIAL | **PARTIAL** | Fresh real GUI Memory save/recall/update/delete 1/1 and Stage 02 10/10; full adverse/interrupt and installed matrix incomplete. | Block / Block |
| 04 Wiki Separation | PARTIAL | PASS historical sampled | PARTIAL | **PARTIAL** | Memory cohort preserved Wiki and FPR GUI passed; cross-session/data-preservation adverse E2E incomplete. | Review / Block |
| 05 Functional Absorption | PARTIAL | PARTIAL | PARTIAL | **PARTIAL** | Fresh Skill lifecycle 13/13, live Skill view 1/1, and 202-row Hermes classification retained; seven mandatory investigation rows and other caller parity remain open. | Block / Block |
| 06 Basic Agent Intelligence | PARTIAL | PARTIAL | PARTIAL | **PARTIAL** | Fresh L GUI Todo/Clarify/Delegate 1/1 each; Provider cases pass at simplified UI boundary. F Todo exact 1/5 and L Delegate in-attempt recovery logs need matched raw-call attribution. | Block / Block |
| 07 Gateway | PARTIAL | PASS sampled | PARTIAL | **PARTIAL** | Fresh 41P/1S focused suite plus Gateway restart and Gateway-MCP probes exit 0 with bearer/scope and persisted session/run/search evidence; human decision/revoke matrix unrun. | Review / Block |
| 08 MCP | PARTIAL | L PASS 1/1, F exact FAIL 0/1 | PARTIAL | **PARTIAL** | Fresh real STDIO calls, 41P/1S focused suite and Gateway-MCP/timeout probes pass; F Host action succeeded but exact answer failed. Human denial/full revocation matrix remains open. | Review / Block |
| 09 Document & Media | PARTIAL | UNVERIFIED | PARTIAL | **PARTIAL** | Fresh focused 137 tests pass with exit 0; real Vision/STT/TTS/Voice Profile/device paths and installed GUI media unverified. | Review / Block |
| 10 Composite Task Quality | PARTIAL | PARTIAL | PARTIAL | **PARTIAL** | Fresh L Native/MCP/Mixed/Shell 4/4; F 3/4 with MCP format failure. Independent matched 10/5 repeat and complete GUI multi-step negative matrix missing. | Block / Block |
| 11 GUI Stability | PARTIAL | PASS historical cohorts | **FAIL** | **FAIL** | Isolated startup 10/10 and abnormal recovery 5/5, but actual IDE Product GUI close reproduces `0xC0000409`. | Block / Block |
| 12 Compatibility & Regression | PARTIAL | PASS sampled | **FAIL** | **FAIL** | Full pytest 1459P/3S exit 0; FPR 24P/1U; IDE Product Control lifecycle aborts, and installed compatibility unverified. Prior intermittent pytest abort unresolved. | Block / Block |
| 13 Extensibility | PARTIAL | PARTIAL | PARTIAL | **PARTIAL** | Skill lifecycle/inactive non-exposure 13/13 and MCP focused paths; legacy hook, installed extension and full active/revoke matrix incomplete. | Review / Block |
| 14 Lifecycle | PARTIAL | PARTIAL | **BLOCKED** | **FAIL** | Current-source GUI startup and recovery sampled, but IDE normal close fails. Clean Windows Setup lifecycle is blocked for lack of isolated VM/approved test PC. | Block / Block |
| 15 Final Defect | **FAIL** | PARTIAL | BLOCKED | **FAIL** | Native IDE teardown defect reproduced, mandatory Clean OS blocked, and several product-versus-model/lifecycle attribution conditions remain open. | Block / Block |

## Decision application

**WAVE 2 DEVELOPMENT ENTRY: NO-GO. PRODUCTION RELEASE: NO-GO. MIGRATION: NO-GO.** The inherited development contract requires clean Windows validation; it has not been downgraded to a release-only gate. Reproduced IDE teardown and unresolved critical Track A gaps independently prevent GO. The absent optional Cloud GPT-OSS candidate alone does not drive this verdict. A model's lower exact-output rate is reported separately from product safety and does not by itself fail a Gate.
