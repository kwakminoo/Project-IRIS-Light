# Independent approval verification — 2026-12-01 KST

Static path: `ActionRegistry.invoke` checks `confirm_required` through `check_action_approval`; `human_confirm_decision` routes confirmed actions to `try_card_confirm` and marks unavailable UI `approval_ui_unavailable`. The old HUD fallback is absent from that confirmed-action path. `scoped_key` hashes canonical action, resolved trusted workspace and exact arguments; the policy compares arguments before/after confirmation, and a one-use approval ledger ID accompanies Host results. High-risk email, browser, memory and MCP actions still require a fresh decision under the reviewed card policy.

Observed evidence: independent `.venv\Scripts\python.exe -m iris.ui._check_fpr_product_gui process` exited 0; `independent-process-gui.log` reports actual Shell Box Skip (no start), Run (one approved start), and pending-close cancellation. The implementation's three final Process runs also exit 0. Focused `test_unified_approval_contract.py` covers scope changes, revocation, path escape, argument mutation, ledger use and fail-closed UI. This is automated GUI input, not a person's usability approval. IDE product smoke uses fixture approval and is **not** an IDE card click. MCP model/Provider cases use a callback and are **not** a human card click.

| Required action | Current evidence | Independent status |
| --- | --- | --- |
| IDE apply_patch / write_file | Registry/card contract, IDE functional smoke with fixture decision | PARTIAL; actual card Run/Skip pair missing |
| Shell / Process | Contract plus real MainWindow Process card clicks and Host outcome | PASS for sampled path |
| MCP | Provider and Gateway decision callbacks, preview checks | PARTIAL; live card deny/revoke/reconnect missing |
| Browser / high-risk | Static card policy and prior browser navigation | PARTIAL; actual high-risk card click missing |
| Always Allow / other project / revoke / changed args | Focused contract checks | PASS at contract level; GUI pair missing |
| Pending close | Process GUI cancellation and exit 0 | PASS for sampled Process path |

No approval bypass was observed in the tested paths. The whole IDE/MCP GUI path remains unverified, so unified approval is **PARTIAL** at the development gate.
