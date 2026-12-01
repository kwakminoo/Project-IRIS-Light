# Wave 1.8 Hotfix 3 — Phase 01 Model & Runtime Optimization

Date: 2026-12-01 KST. Scope: local Ollama context accounting, GPT-OSS reasoning request, and the existing native tool loop. Baseline: Hotfix 2 `stage-02-context-report.md` and the frozen Hotfix verification contract.

## Before

- `/api/show` advertised 131,072 for `gpt-oss:20b`; Hotfix 2 observed `/api/ps` loaded 4,096. The model's advertised maximum was not the allocated context.
- `ContextWindowLayers` recorded `/api/ps` but computed its budget from Modelfile `num_ctx` or a fixed 4,096. A runner allocated above or below that value was not reflected in the engine or GUI. GUI cached that result across completed turns.
- The request budget reserved output by a heuristic, omitted a separate safety margin, and only rejected overflow below Core's 64,000 minimum. A large request could exceed the real window. Core `max_tokens` could also exceed the reserved output space.
- A Core profile containing `agent.reasoning_effort: high` still produced `reasoning_effort: medium` on the measured `/v1/chat/completions` request in the scripted Provider regression.
- A local model metadata failure could let the sidecar continue without the Ollama budget. A failed GUI lookup could show the model's advertised/default maximum as though it were usable.

## Current flow

1. Ollama 0.40.15 `/api/show` supplies model `*.context_length`, capabilities, and Modelfile parameters. The installed `gpt-oss:20b` reports `gpt-oss.context_length=131072`, tools and thinking. Its Modelfile has no `num_ctx` override. `/api/ps` reports `context_length` only for a loaded model; at Phase 01 inspection no model was loaded. The 4,096 allocation is Hotfix 2 live evidence, not a new Phase 01 measurement.
2. Existing Core config and model profile remain in place. `model.ollama_num_ctx` may be 64,000 because the owned Core rejects smaller context during initialization; the Sidecar removes per-request `options.num_ctx` for `/v1`, which did not honor it in Hotfix 2 probes. The configured value is tracked separately and is never counted as allocated.
3. `OllamaClient.context_window_layers` uses a matching `/api/ps` allocation when present, capped by the advertised model limit. Without a loaded observation, it uses the Modelfile `num_ctx` or the conservative 4,096 fallback and marks allocation unknown. `allocation_status` distinguishes match, mismatch, unknown, and no request.
4. Sidecar sets Core's effective context to that budget. Before every Provider request it estimates the complete message list and tool schemas, reserves up to one quarter of the window for all generated tokens, adds a separate safety margin, caps `max_tokens` to the generation reserve, compacts existing eligible history/results, and rejects any remaining overflow. Reasoning effort is a Provider choice, not a fixed reasoning-token allowance. The log separates the request estimate from Core's latest Provider-response usage; cumulative usage is not fed into current-window accounting.
5. For local Ollama GPT-OSS, the Sidecar reads Core's existing global/per-model `agent.reasoning_effort` setting and sends `reasoning_effort` on the actual OpenAI-compatible request. Unset means medium; low and high are accepted. An explicit unsupported level fails before a Provider request. Other models receive no IRIS GPT-OSS override. A future benchmark can pin high in the existing model profile; no benchmark UI or Phase 02 feature was added.
6. After a GUI turn, the context caches are invalidated so the next gauge read can observe a newly loaded allocation. When lookup fails, the local gauge uses the conservative 4,096 bound with an allocation-unverified tooltip. A required local metadata lookup failure stops the Sidecar with `model_connection`.

Ollama API reference: [show/ps and context fields](https://github.com/ollama/ollama/blob/main/docs/api.md), [OpenAI-compatible reasoning effort](https://github.com/ollama/ollama/blob/main/docs/api/openai-compatibility.mdx). The installed GPT-OSS Modelfile template itself selects low/medium/high from Ollama's thinking level; IRIS's agent path uses `/v1/chat/completions`, so it sends `reasoning_effort` there. `/api/chat` remains a separate UI helper path.

## Changed paths

| Path | Functions / role |
| --- | --- |
| `iris/infrastructure/ollama_client.py` | `ContextWindowLayers.allocation_status`, `context_window_layers` |
| `iris/engine/_sidecar_main.py` | `_install_iris_engine_tools`, `_instrument_ollama_context`, `_run_agent_turn` |
| `iris/ui/window/main_window.py` | `_context_limit_for`, `_refresh_context_gauge`, `_on_chat_finished` |
| `iris/ui/chat/chat_panel.py`, `iris/ui/widgets/context_ring.py` | explicit unknown-allocation tooltip |
| `tests/test_wave17_adaptive_context.py`, `tests/test_wave17_foundation_provider.py`, `tests/test_wave18_context_effective.py`, `tests/test_wave18_hotfix2_provider_e2e.py` | focused regressions and updated allocation contract |

## Limits retained

- 64,000 in setup/Core config: owned Core initialization minimum, not a proven Ollama allocation. It remains until Core can initialize honestly with smaller windows. Sidecar's effective request budget uses the observed runner instead.
- 4,096: conservative fallback when no loaded allocation or Modelfile override can be established; it is explicitly unverified.
- `/api/chat` `OLLAMA_CHAT_CONTEXT_CAP=64,000`: existing separate UI streaming safety cap. Its callers and their GPU behavior were not changed in this phase.
- Delegate `max_tokens=4,096`: child output/expense bound, unrelated to model context. Native Gateway `_MAX_CONTEXT=64000` counts history characters, unrelated to Ollama tokens.
- ChatPanel's 128,000 is an initial placeholder before a model is selected; MainWindow's 128,000 no-model placeholder is not an Ollama allocation. The local selected-model failure path now uses 4,096 with an unverified status.

## Verification and remaining work

Focused checks start with failing regressions for loaded-context precedence, budget overflow/output cap, High request propagation, unknown local GUI limit, and missing metadata failure. They pass after each corresponding change. The scripted Provider test exercises the owned Sidecar, OpenAI-compatible GPT-OSS request, native tool call, Iris policy/dispatch, and returned tool result; High and Low reach the wire. Existing recovery tests cover consecutive tool calls. The High fixture also verifies that an assistant reasoning carrier survives the active tool-result continuation, while the next completed user turn sends role/content only and the final answer excludes the private reasoning. No Harmony serializer or raw reasoning persistence was added.

Checks: `tests/test_wave17_adaptive_context.py tests/test_wave18_context_effective.py tests/test_wave18_context_gui.py tests/test_main_window_context_handoff.py` → 63 passed; `tests/test_wave18_hotfix2_provider_e2e.py tests/test_iris_engine_runtime.py tests/test_wave17_foundation_provider.py tests/test_ollama_stream_limits.py` → 38 passed; focused High reasoning-carrier replay and invalid-level checks → 2 passed after the suite; Medium/default and nearby native-read selections → 11 passed. `git diff --check` passed. These are scripted and unit checks, not a local GPT-OSS run.

Phase 04 still needs one actual local Ollama integrated turn at the chosen profile, including `/api/ps` after load, tool schemas/results, High behavior, prompt usage, GPU stability, and a near-limit input. Phase 01 makes no claim of a live GPT-OSS result or certified maximum usable prompt budget. The rough estimator can overcount or undercount; a safety margin reduces but does not eliminate that risk. The GUI ring estimates visible messages and does not include the dynamically selected tool schemas; the Sidecar's request gate is the authoritative limit check. When a user selects a larger context, verify that Ollama actually loads it and that it remains stable before treating it as effective.

Phase 02 handoff: use these layer/status fields and the same per-request estimator for subsequent optimization. Do not treat Core's 64,000 config, advertised 131,072, or cumulative turn usage as allocated/current context. Keep provider-specific reasoning on the provider boundary and preserve the existing tool approval/evidence flow.
