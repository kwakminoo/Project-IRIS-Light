# Seven Hermes essential investigation rows

Inherited inventory `../wave18-hermes-capability-inventory.md` and parity matrix `../wave18-hermes-parity-matrix.csv` remain the 202-row baseline. This report only investigates the seven required rows. A code mapping or absence of caller is not behavioral parity proof.

| ID / inherited capability | Current IRIS implementation and caller | Permission and evidence | Current status |
| --- | --- | --- | --- |
| T15 Browser CDP | `browser.invoke` → `BrowserSession.execute`; original `browser_cdp` name removed from owned registry | Browser action requires confirmation; prior FPR navigation only | UNVERIFIED for CDP equivalence |
| T16 Browser Dialog | Same browser session path; no original `browser_dialog` model action | Sensitive browser confirmation exists; real dialog accept/deny unrun | UNVERIFIED |
| T17 Browser Vault | Browser session/current browser surface, no original `browser_vault` model action | No real credential/vault boundary trial | UNVERIFIED |
| X06 Desktop Project | IDE Companion/Control → `project.*` | Product IDE nine functional actions each trial; native close intermittently AV; human approval pair missing | PARTIAL / lifecycle FAIL |
| X07 Read Terminal | Model/Control → `process.manage` `read_output` by owned run ID | Process GUI Run/Wait/Read proof; contract tests | PARTIAL for upstream semantic parity |
| X08 Close Terminal | Model/Control → `process.manage` `cancel` by run ID | Contract cancel path; IDE terminal close/recovery unrun | PARTIAL |
| D08 Hooks | Legacy `iris_agent_control_sync.py`; default product uses Native Gateway/Control | No active default-product Hermes hook caller proven; activation/removal safety unrun | UNVERIFIED |

The seven rows are not silently reclassified as optional. Browser CDP/Dialog/Vault and Hook behavior need an explicit product requirement and focused proof or an approved scope disposition. X06 cannot close while native IDE exit is unstable.
