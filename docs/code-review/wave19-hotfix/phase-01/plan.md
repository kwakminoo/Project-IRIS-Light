# Phase 01 — ordered checks

1. Runtime allocation: baseline contract fails because no 131072 allocation is observed. Measure current resources; use the unchanged recovery binary on loopback 11437, sequential Q4 then Q8 if supported, with EAGER, one slot/model, cloud disabled. Save runner logs, identity and resource samples. Never change pagefile, weights or stop user processes.
2. Runtime synchronization: failing regression checks for GPT-OSS API context downsizing and stale allocation after tool calls. Make only scoped fixes; run focused/core checks and real installed-Core turns before advancing.
3. Long-context proof: independent synthetic retrieval, constraints, tools, file/command work and reloads, measured by the active runner tokenizer and provider usage. Reserve 16384 output plus window/32 safety. Separate allocation, long inference, tool-work outcomes; no official benchmark runs.
4. Final audit: record measured maximum, configuration/observed/UI distinctions, untouched historical results and remaining limitations.

Existing uncommitted execution-history changes are preserved. Core config currently selects another model; a global 128K override is inappropriate. Historical 32K was a fallback after CUDA warmup failure, not a measured hardware maximum. The 64000 Core initialization/compressor setting and the 64000 native-chat cap are separate paths.
