# Wave 1.8 Hotfix 3 Final Patch — Phase 01: Runtime & Token

Date: 2026-12-02 KST. Baseline: clean `9de1f6f`. Scope: existing Ollama and IRIS budget paths only. This is a configuration and small contract repair, not a formal benchmark or a maximum-context certification.

## Ordered stages and checks

1. **Runtime:** Initial contract failed: user `OLLAMA_NUM_PARALLEL=5`, server log reported five slots, and the previously loaded model had 4,096 context. Saved the original user environment in `final-patch-phase01-ollama-before.json`. With no loaded model and no other client request, restarted the Windows Ollama app with user environment `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_CONTEXT_LENGTH=65536`. The new server log confirmed both values and `n_seq_max=1`. Two minimal High `/v1/chat/completions` attempts failed during CUDA warmup with `ggml_cuda_compute_forward: MUL_MAT failed` / `shared object initialization failed`; `/api/ps` stayed empty. The 65,536 runner had 25/25 GPU layers and F16 KV 1,536 MiB before the crash. This is a failed target, not an allocated or stable result.
2. **Fallback context:** Changed only `OLLAMA_CONTEXT_LENGTH` to 32,768 and restarted with Parallel=1. The daemon log showed both values and one sequence. A minimal High `/v1` request produced 64 completion tokens and ended at `length`; `/api/ps` and `ollama ps` then reported `gpt-oss:20b`, digest `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe`, **32,768 allocated**, 100% GPU, `llamacpp` runner. A separate actual IRIS Sidecar High turn returned `READY` and `TurnFinished`. The latter is the basic agent execution check. No near-limit prompt, long output, sustained session, or formal benchmark was run.
3. **Token contract:** Three focused checks failed before the edit: benchmark reserve was not an input-budget parameter, profile capture rejected an explicit generation cap, and Provider overflow preflight still used the ordinary reserve. They pass after the change. `input_budget()` now accepts an explicit generation reservation. The benchmark profile accepts `--max-generation-tokens`; the Sidecar validates it against the observed allocation and uses the **same** amount for preflight, available input, Provider `max_tokens`, and logging. General chat retains `min(8192, max(64, window/4))`. Profile version hashing now covers the `iris` source tree; a captured JSON previously invalidated itself on immediate verification.

## Observed environment and budget

| Item | Before | Phase 01 selected / observed |
| --- | --- | --- |
| Ollama | 0.40.15 | 0.40.15 |
| Model | GPT-OSS 20B, MXFP4, digest above | unchanged; no model weight or download change |
| Parallel | user environment 5; prior five slots | user environment 1; daemon log `OLLAMA_NUM_PARALLEL:1`, runner `n_seq_max=1` |
| Context | prior `/api/ps` 4,096; model advertises 131,072 | environment 32,768; `/api/ps` and `ollama ps` 32,768 |
| KV cache | F16 | F16, 768 MiB main KV plus 18 MiB auxiliary KV; no Q8 change |
| GPU | RTX 5070 Ti 16,303 MiB | 25/25 layers; 14,255 MiB used, 1,741 MiB free immediately after minimal request |
| Ordinary output / input | cap 8,192 at large windows | 8,192 output; 23,552 input before tool schemas at 32,768 |
| Benchmark output / input | profile 1,024 at 4,096 | **16,384** output, **15,360** input before tool schemas at 32,768; 1,024 margin |

The 16,384 generation reservation includes reasoning, final answer, and generated tool calls. The full request estimate includes system text, selected schemas, messages, and prior tool results. The Provider gate enforces `estimated_input + 16,384 + 1,024 <= 32,768`; it rejects overflow before inference. This is a coarse token estimate, so it is a safety preflight rather than exact tokenizer parity. The isolated benchmark contract currently grants zero tools. A 32,768 output cap would leave no pre-schema input after the 1,024 margin, so 16,384 was selected. Formal task input requirements have not yet been measured.

## Remaining limits and verification

- The Sidecar's ordinary `tool_window=min(context_length,8192)` controls schema selection and deferred tool listings, not Ollama's loaded context. The benchmark path now passes its actual window to that selector, but isolated benchmark turns grant zero tools. Ordinary tool exposure remains bounded; no approval or schema safety gate was removed.
- Core's 64,000 minimum is initialization configuration, not an Ollama allocation. At 32,768 the auxiliary Core compressor is disabled and IRIS uses its existing local prompt gate. The GUI ring still describes **ordinary chat** using its visible-message estimate and does not claim dynamic schema tokens or benchmark capacity. Its ordinary reserve is therefore unchanged.
- The 4,096 fallback remains marked unverified for ordinary first loads. Benchmark capture requires `/api/ps`; the Sidecar refuses a benchmark turn when the loaded allocation is absent or differs from the profile, and rechecks it before each Provider call. A runner that unloads after five minutes requires a fresh load and profile observation before benchmark work.
- Focused and relevant Iris checks: `tests/test_wave18_hotfix3_final_patch_phase01.py`, `tests/test_wave18_hotfix3_phase03.py`, `tests/test_wave18_context_effective.py`, `tests/test_wave18_hotfix2_provider_e2e.py` — 40 passed. One raw High request at 32,768 and one integrated IRIS High turn checked basic execution. `git diff --check` passed. The profile remains **incomplete** because seed behavior, full sampler parity, and a formal adapter are unverified.

The selected 32,768 is a **basic-load and short-turn verified value**, not a maximum stable context. The 65,536 CUDA warmup failure was reproducible twice; its deeper driver/resource cause is unproven. No 131,072 attempt was justified. No official benchmark score was produced.

Classification: the 65,536 failure is **UNRESOLVED** between driver/runtime behavior and resource pressure; the 32,768 short turn is a limited Track C/B observation, not a Track A certification or model-quality score. The profile's self-invalidating hash was an **IMPLEMENTATION_DEFECT** and was fixed.

## Restore and Phase 02 handoff

The original user settings were `OLLAMA_NUM_PARALLEL=5`, no `OLLAMA_CONTEXT_LENGTH`, and no `OLLAMA_KV_CACHE_TYPE`. Restore with `[Environment]::SetEnvironmentVariable('OLLAMA_NUM_PARALLEL','5','User')` and `[Environment]::SetEnvironmentVariable('OLLAMA_CONTEXT_LENGTH',$null,'User')`, then fully quit and restart the Ollama app. A newly started server must show the intended values in `server.log`; editing environment variables alone does not change its current process. Official Windows restart and context guidance: [Ollama FAQ](https://docs.ollama.com/faq).

Phase 02 should take the observed 32,768/16,384 profile as a starting contract, measure the intended benchmark inputs and completion behavior, and decide whether they fit 15,360 pre-schema input. Keep formal scoring blocked until seed and sampler parity, per-call finish reasons, and adapter limits are verified. Do not infer long-context stability from the Phase 01 short turn.
