# Phase 01 supplemental gate

Initial gate: **CONDITIONAL_READY**, so independent Phase 02 implementation proceeded. Partial CPU offload and one response-format miss are not a common runtime blocker.

The selected profile remains GPT-OSS 20B, original digest `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe`, MXFP4 weights, 131,072 context, Q8 K/V, Flash Attention, EAGER, one parallel sequence, one loaded model per dedicated server, High reasoning, no cloud fallback. The dedicated endpoint is `127.0.0.1:11437`; the user's normal 11434 configuration is unchanged.

Phase 01 `/api/show`, `/api/ps`, n_ctx/n_seq_max, actual K/V and inference evidence remain valid historical evidence. Phase 02 independently verified the dedicated runner again before its tests. Do not confuse that with the final loading state: a model can be safely unloaded while its validated profile remains selected.

CPU offload is acceptable for the bounded validated sample: 25/25 layer assignment still included two overflowing MoE portions. `/api/ps` memory difference was 1,600,819,035 bytes, about 11.1% of reported model allocation. This is a memory placement ratio, **not** a CPU compute-time or whole-layer ratio. Main Q8 KV was 1,632 MiB plus 9.56 MiB sliding-window KV. Original logs/throughput lines are in `cpu-offloading-analysis.json`.

Identical Phase 01 long requests had 104,165 input tokens: Q4 generated 629 in 33.02 s; Q8 generated 362 in 31.02 s. Q8 long native tool dispatch and seven-call installed-Core file/command work succeeded. Q8 reloads took 14.95 and 11.70 s. These are measured workload timings; they do not isolate a causal CPU-offload slowdown because generation, cache precision and placement differ. No forced context reduction or backend change was justified.

Current hardware was measured again: at Phase 02 entry Windows available memory was 22,518 MiB, Commit 53,842,845,696 / limit 84,885,753,856 bytes. GPU showed 1,134/16,303 MiB, driver 610.88, CUDA driver 13.3; Windows/WSL checks found no IRIS-Model training. WSL docker-desktop held existing service processes and about 907 MiB used RAM, with no swap used. Historical figures are separately labeled.

During the first multi-step attempt, global Commit headroom fell to 5.39 GiB; a later launch guard refused further loading, and another server had `nomic-embed-text` loaded. The owned 11437 runner was unloaded while idle; other servers/processes were not stopped. Corrected-script replay is governed by the final GPU status file. The experiment now also cancels below 8 GiB Commit headroom and has explicit call/time limits.

After the other model naturally expired, the corrected combined replay ran but was cancelled below 8 GiB Commit headroom after an 8,192-token first response without a tool call. A focused actual-Core saved-result search/read subsequently passed (three model calls, two queries, no source rerun), as did final ordinary chat. Final `/api/ps` again showed 131,072 and the same partial placement; latest runner logs showed n_seq_max=1, actual q8_0 K/V and Flash Attention. This supports bounded use, not unrestricted concurrent-workload stability.

No CUDA/OOM retry loop, page-file change, training process interruption, F16 comparison, stress test or official full benchmark. Those last three remain deferred work, subject to Phase 03 scope and resource gates.
