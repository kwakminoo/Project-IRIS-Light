# Wave 1.8 Hotfix → Wave 2 handoff

**Wave 2 entry is BLOCKED (independent RV-07 NO-GO).** This is a scope handoff, not authorization to begin U07–U11. Source and evidence: `.tmp/wave18-hotfix-verification/rv-00/source-fingerprint.json`, `wave18-hotfix-final-verdict.md`, `wave18-hotfix-gate-results.md`.

| Unit | Existing foundation on current source | Work retained for Wave 2 after entry | Pre-entry blocker / ownership |
|---|---|---|---|
| U07 Agent Performance | Local Native/MCP/Mixed 10/10; effective context honesty tests and `/api/ps` 4096. | Dynamic profiles, prompt/context optimization, parallel reads, caching and measured latency/token baselines. | Product-boundary Track A and matched-context measurement; HF06/RV07. Do not reimplement working tool routes. |
| U08 Memory & Skill | GUI Memory CRUD and new-session recall 1/1; Skill contract checks PASS. | Semantic retrieval, procedural reuse and advanced memory behavior. | Live Memory exit ×10, independent Skill reuse/failure product evidence, essential parity; HF02/HF04. |
| U09 Orchestration | Todo 4/5, Clarify 5/5, Delegate 3/5; rejected invalid arguments were safe. | Advanced planning, dependencies, multi-agent resource/permission controls. | Exact-task deterministic E2E and six-condition model attribution; Delegate live exits ×10; HF04/HF02. Do not call current failures a certified model limitation. |
| U10 Provider & MCP | Ollama local tool use and Gateway/MCP fixture checks PASS; free Nemotron preflight and Engine Native/Mixed sample PASS. | Wider provider interoperability and MCP extension lifecycle. | FPR IDE product Control, full transport/human approval matrix and matched provider comparison; HF06/RV07. NVIDIA Cloud20B ID is optional BLOCKED, without substitution. |
| U11 Extended Capabilities | Existing Browser/Routine/Vision/Voice/PDF components retained; full pytest green. | Approved browser/computer use, routine and image capabilities; selectively deferred Hermes rows. | Routine live exits ×10, media/Voice/PDF product matrix and essential parity; HF02/HF05. |

Wave 3 U12–U16 retain their original Headless/Sandbox/Trajectory/Batch Evaluation/Dataset Export purpose. Nothing from the Wave 2 entry deficit is hidden by moving it to Wave 3. Resume only after the bounded return queue in `wave18-hotfix-final-verdict.md` is resolved and independently certified against one final fingerprint.
