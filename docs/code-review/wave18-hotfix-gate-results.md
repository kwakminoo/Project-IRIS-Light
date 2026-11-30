# Wave 1.8 Hotfix — Independent 15-Gate certification

Source: `.tmp/wave18-hotfix-verification/rv-00/source-fingerprint.json` (HEAD `fed0c882`, recorded dirty tree). Status vocabulary and Gate names follow the frozen Common Contract. A = deterministic product correctness; B = live model performance; C = environment/infrastructure. `PARTIAL`, `UNVERIFIED` and `BLOCKED` are not PASS. Command and raw-result index: `wave18-hotfix-independent-verification.md`.

| Gate | A | B | C | Overall | Evidence / first failure / remaining check | Wave 2 | Release |
|---|---|---|---|---|---|---|---|
| 01 Product Execution + Context | PARTIAL | PASS sampled | PARTIAL | **PARTIAL** | Local Native/MCP/Mixed 10/10; loaded window 4096; provider-boundary negative E2E, overflow, model removal and long-input product cases unverified (`rv-01`, `rv-02`, `rv-03`). | Block | Block |
| 02 Runtime Independence | PARTIAL | PASS sampled | PASS sampled | **PARTIAL** | Owned PIN/manifest and three authority guards PASS; no `:8642` needed in sampled path. Full import/subprocess/attack matrix not independently exhausted (`rv-04`). | Review with Gate 15 | Block |
| 03 Memory | PARTIAL | PASS 1/1 | PARTIAL | **PARTIAL** | GUI CRUD/new-session recall/delete PASS; first historical SIP AV; 10 fresh live Memory exits and broad cancel/restart cases missing (`rv-03`). | Block | Block |
| 04 Wiki Separation | PARTIAL | PASS sampled | PASS sampled | **PARTIAL** | GUI Memory run preserved Wiki; focused contracts PASS. Multi-session/data-preservation and adversarial product E2E missing (`rv-03`). | Review | Block |
| 05 Functional Absorption | PARTIAL | PARTIAL | PARTIAL | **PARTIAL** | Hermes PASS5/PARTIAL13/UNVERIFIED184; 74 disposition-UNVERIFIED and seven W18 investigation rows unresolved. Skill live reuse and essential parity not independently demonstrated (`rv-04`). | Block | Block |
| 06 Basic Agent Intelligence | UNVERIFIED | PARTIAL | PASS sampled | **PARTIAL** | Todo 4/5, Clarify 5/5, Delegate 3/5; Todo/Delegate first failures preserved. Exact-task deterministic E2E and six-condition model attribution missing (`rv-02`). | Block | Block |
| 07 Gateway | PARTIAL | PASS sampled | PASS sampled | **PARTIAL** | `gateway-mcp` and `gateway-restart` exit 0; scoped auth/approval/SSE/restart fixture evidence. Full human GUI denial, webhook/revoke/rate-limit matrix missing (`rv-05`). | Review | Block |
| 08 MCP | PARTIAL | PASS sampled | PASS sampled | **PARTIAL** | Local MCP 10/10, Gateway-MCP and timeout checks PASS; full STDIO/HTTP/SSE, registration and denial matrix not independently complete (`rv-02`, `rv-05`). | Review | Block |
| 09 Document & Media | PARTIAL | UNVERIFIED | PARTIAL | **PARTIAL** | Full suite green, TTS cached model 3/3; live 201-page PDF/real WAV/Vision/Voice and optional Voice profile not certified (`rv-05`). | Review | Block |
| 10 Composite Task Quality | UNVERIFIED | PARTIAL | PASS sampled | **PARTIAL** | Native/MCP/Mixed 10/10; Shell ×10, matched-context, full GUI comparison and deterministic multi-step negatives missing (`rv-02`). | Block | Block |
| 11 GUI Stability | PARTIAL | PARTIAL | PARTIAL | **PARTIAL** | Mixed 1/1, Memory 1/1, approval 5 fresh repeats plus FPR run PASS. Historical approval AV; full interruption and per-feature ×10 live process evidence missing (`rv-03`, `rv-05`). | Block | Block |
| 12 Compatibility & Regression | PARTIAL | PASS sampled | PARTIAL | **PARTIAL** | Full pytest 1431P/3S; FPR-13 24P/1U. IDE product Control scenario remains UNVERIFIED (`rv-05`). | Block | Block |
| 13 Extensibility | PARTIAL | UNVERIFIED | PARTIAL | **PARTIAL** | Contract/runtime guards green; live Skill/Plugin/Native/MCP extension lifecycle and inactive non-exposure not complete (`rv-01`, `rv-04`). | Review | Block |
| 14 Lifecycle | PARTIAL | PARTIAL | **BLOCKED** | **BLOCKED** | Isolated FPR L6 PASS and MainWindow close 10/10; old Setup hash, no current-source clean Windows install; Memory/Routine/Delegate live exits ×10 missing (`rv-00`, `rv-03`, `rv-05`). | Block under fixed contract | Block |
| 15 Final Defect | **FAIL** | PARTIAL | BLOCKED | **FAIL** | Required A gaps, unresolved Todo/Delegate/lifecycle attribution, FPR IDE U and clean OS blocker. No observed P0, but foundational P1 closure not proven. | Block | Block |

## Decision application

**WAVE 2 DEVELOPMENT ENTRY: NO-GO. PRODUCTION RELEASE & MIGRATION: NO-GO.** Gate 15 fails and Gate 14 is blocked under the unchanged development contract. The NVIDIA Cloud20B candidate's catalog absence is a separate optional C blocker; it does not by itself drive the development verdict. The 4/5 Todo and 3/5 Delegate model completion rates are not automatic failures: the blocker is missing deterministic E2E and unresolved product-versus-model attribution.

The original historical Gate results at `wave18-gate-results.md` used HEAD `98a0298` plus a different dirty fingerprint. They were not copied as current PASS. This table is the current independent status, including fresh reruns and the first failed attempts retained in `.tmp/wave18-hotfix-verification/`.
