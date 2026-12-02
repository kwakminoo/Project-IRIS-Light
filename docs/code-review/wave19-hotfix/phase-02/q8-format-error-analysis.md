# Q8 format error analysis

Original evidence: Phase 01 `131072-q8_0/tools-quality.json` and `long-tool-followup.json`. Expected a bare receipt string. Actual assistant content was valid JSON: `{"receipt": "RECEIPT-AX-7391"}`. The receipt was correct; the wrapper violated the requested final format.

| Candidate cause | Evidence / conclusion |
|---|---|
| Model function/JSON generation | Correct native function call and all three arguments; follow-up format obedience failed. Valid JSON is not a JSON syntax error. |
| Harmony parser | Native call and follow-up parsed successfully; no parser-failure evidence for this case. Preserve the patched parser. |
| IRIS schema/serialization | The original comparison used direct provider calls and the same schema; values arrived correctly. No demonstrated shared schema bug. |
| Native conversion | Actual call was dispatched; the returned receipt was recognized. |
| Streaming parser | Original failing follow-up was nonstreaming. It does not establish a streaming defect. Ordinary streamed Core turns separately succeeded. |
| Generation ceiling | 18 generated tokens, finish `stop`, maximum 16,384. Not a length cutoff. |
| Input overflow | 104,270 provider prompt tokens ≤110,592 reserved input budget. No overflow evidence. |
| Q8 precision/backend | Not established. Q4's same long tool request failed to produce a native tool call, so the evidence does not support switching to Q4 as a quality fix. |

Do not claim a causal Q8 quantization defect from one formatting miss. The known case already identifies the visible problem; another GPU Q4/Q8 ablation is unnecessary for the storage/selection fix and was not run. The limitation remains documented rather than patched by rewriting model output into the desired answer.

The new Phase 02 attempt separately exposed invalid `start_line=0` / excessive `line_count` in a new tool call. Host validation correctly rejected them. Descriptions now spell out 1-based / 1–100 bounds. An unrelated fixture rejected valid `rel_path`; that adapter is fixed. Neither incident proves a Harmony parser or Q8-only defect. The first attempt and corrected replay status are retained separately.
