# Stage 02 — effective context report

Date: 2026-12-01 KST. Baseline: `.tmp/wave18-hotfix2/stage-02/baseline.json`, HEAD `ef303f97553b8c45991a14cf8add35d4cf7d8706`. All seven Stage 01 source/contract hashes matched at start. Stage 02 later made unrelated failing-test-backed Skill Host Evidence, GUI Routine model-route, Delegate Child cleanup and Routine Worker close fixes; no context code was changed. Windows 10.0.26200, Python 3.13.7, Ollama 0.40.15.

## Layers observed

| Model | Advertised | Requested by preflight | Effective loaded | Product safe usable estimate | Endpoint proof |
| --- | ---: | ---: | ---: | ---: | --- |
| `gpt-oss:20b` | 131,072 | none | 4,096 after load | 4,096 | `/api/show`, `/api/ps`, real tool and stream requests |
| `openai/gpt-oss-20b` | model family 128k; endpoint unavailable | none | unknown | unknown | Absent from approved free catalog; 0 model attempts |
| `nvidia/nemotron-3-ultra-550b-a55b` | model card up to 1M; NIM native 256k | none | unknown on this free endpoint | unknown | Catalog, tool and streaming requests succeeded; no free-endpoint context claim |

The local model's 131,072 metadata value is **not** its loaded or demonstrated usable context. The GUI `_context_limit_for` uses `safe_usable_budget` for Ollama and presents advertised capacity separately. Source: `iris/infrastructure/ollama_client.py:395-431`, `iris/ui/window/main_window.py:2126-2190`. Focused context, attachment, GUI handoff and Host Evidence tests passed (194 tests total across two commands; see below). These tests support product logic but are not an actual near-limit GUI turn.

OpenAI describes GPT-OSS 20B as 21B total/3.6B active with 128k context ([primary source](https://openai.com/index/introducing-gpt-oss/)). NVIDIA describes Nemotron 3 Ultra as 550B total/55B active, up to 1M context ([model card](https://build.nvidia.com/nvidia/nemotron-3-ultra-550b-a55b/modelcard)); its NIM guide distinguishes the native 256k profile from explicit extended serving ([NIM guide](https://docs.nvidia.com/nim/large-language-models/2.0.6/day-0/get-started-nemotron-3-ultra.html)). None of those published capacities proves the free endpoint's effective allocation.

## Synthetic direct-Provider probe (Track C)

Commands: `.venv\Scripts\python.exe .tmp/wave18-hotfix2/stage-02/context_probe.py` and `context_explicit_probe.py`. Full inputs were synthetic; only counts and short answer excerpts were retained in `context-provider-probe.json` and `context-explicit-probe.json`.

| Synthetic words | Input chars | `prompt_eval_count` | `eval_count` | Outcome |
| ---: | ---: | ---: | ---: | --- |
| 100 | 1,605 | 498 | 64 | HTTP success, no final content in 64 generated tokens |
| 2,800 | 42,107 | 2,050 | 64 | HTTP success, no final content |
| 6,000 | 90,107 | 2,050 | 64 | HTTP success, no final content |

Repeating the 2,800-word probe with `num_predict=128` gave `prompt_eval_count=2050` both without and with explicit `num_ctx=4096`; both responses ended with `done_reason=length` and contained only thinking text. This demonstrates that **these requests did not process the full synthetic input** and could not prove first/last marker recall. It does not establish the exact truncation mechanism or a universal 2,050-token capacity. The product's 4,096 `safe_usable_budget` has no explicit output or tool-schema reserve (`reserved_output=None`, `tool_schema_budget=None`) and therefore is **not independently certified as usable prompt budget**. Classification: **UNRESOLVED**, with an observed risk of overstatement near the limit. No product code was changed without a matched failing product turn.

## Scenario coverage

| Requirement | Evidence | Result |
| --- | --- | --- |
| Short input and streaming | Local and Nemotron preflight tool/stream probes; local live tasks | PASS within tested sizes |
| Long/near-limit/overflow | Direct Provider probes above; product adaptive-context regression tests | PARTIAL; full GUI/Engine near-limit behavior unverified |
| Multiple tool schemas, large tool output, content-only compaction | `tests/test_wave17_adaptive_context.py` and `tests/test_wave17_turn_context.py` | Test PASS; live near-limit turn unverified |
| Attachment processing | `tests/test_attachment_pipeline.py`, `tests/test_attachment_store.py` | Test PASS; matched live model turn unverified |
| Context change and model handoff/removal | `tests/test_model_context_handoff.py`, `tests/test_main_window_context_handoff.py`, `tests/test_wave18_context_gui.py` | Test PASS; installed-GUI behavior unverified |
| Provider reported versus effective | Live `/api/show` and `/api/ps`, GUI logic test | PASS for distinction; actual safe budget unresolved |
| Context Ring honesty | GUI unit test and source inspection | PASS for distinction under test; on-screen near-limit visual check unverified |

Commands: `python -m pytest -q tests/test_wave18_context_effective.py tests/test_wave17_adaptive_context.py tests/test_model_context_handoff.py tests/test_wave18_context_gui.py tests/test_wave17_memory.py tests/test_wave17_skill_tools.py tests/test_wave18_skill_product.py tests/test_wave18_product_lifecycle.py tests/test_wave18_delegate_execution.py` → 100 passed; `python -m pytest -q tests/test_attachment_pipeline.py tests/test_attachment_store.py tests/test_main_window_context_handoff.py tests/test_wave17_turn_context.py tests/test_wave18_host_evidence.py` → 94 passed. Both used `.venv\Scripts\python.exe` and `PYTHONPATH` set to repository root.

Stage 03 handoff: reproduce a real GUI/Engine turn near loaded limit with tool schemas and output reservation, compare actual sent token count to the ring, then create a failing regression before changing budget logic. Keep advertised, requested, loaded and usable fields separate. This is a handoff item, not a Stage 03 execution.
