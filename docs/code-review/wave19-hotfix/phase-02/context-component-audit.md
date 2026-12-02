# Component audit

All costs below refer to the captured independent ordinary-turn fixture unless specified. `estimate` means Core's rough estimator, not tokenizer measurement. The actual provider total was 1,075 before and 668 after the selector change. Components are not additive exact provider billing categories.

Additional exact runner-tokenizer measurements of saved JSON groups are in `provider-component-tokens.json`: ordinary system 399→399, user 29→29, tools 1,174→372, prior assistant/tool results 0. These are serialized component counts, not sums of Harmony prompt usage. Later Artifact-loop captures omit private reasoning under the existing privacy policy; their component counts describe the saved projection only, not the complete original assistant history.

| Component | Storage / code | Model delivery | Baseline cost | Duplication / external management | Decision |
|---|---|---|---|---|---|
| Identity / SOUL | Core `agent/system_prompt.py`, user's SOUL.md | Identity at each request | Part of system estimate 491; user SOUL not read into public artifacts | Full SOUL retained at 128K; small-window shortening already logged | Preserve user identity |
| Runtime behavior | `_sidecar_main._TOOL_RESULT_POLICY` | Stable system prefix | Part of 491 estimate | Tool-use success, trust boundary and scope policies | Preserve essential rules |
| Setup Protocol | installation modules / setup docs | Not ordinary inference input | 0 in captured payload | Installer responsibility | Unchanged |
| Full tool registry | Speak allowlist / immutable host bindings | Previously ambient subset + deferred listing | All serialized schemas measured in before JSON | External registry already exists | Keep external |
| Visible schemas | `tool_surface.py` | Request-time subset | General question: 1,174 tokenizer tokens at compact selector; 3,308 at 128K selector | Context-dependent expansion | Request relevance at every window |
| Search / describe output | Sidecar bridge | Only when called | 0 in baseline | Discovery by capability/exact name | Keep names and schemas |
| Current request | `chat_messages`, `ChatTranscript` | Always | History/request estimate 23 | No redundant historical auto search | Preserve verbatim |
| Conversation | SQLite, `chat_context.py` | Active history; compact reference with message IDs | 0 prior turns in fixture | Original transcript preserved | Stop destructive provider pruning |
| Task / plan | `turn_todo.py`, session JSON | `todo_list` on demand | 0 | Existing status/dependencies/attested evidence | Reuse; no new task engine |
| Tool calls | Core messages, optional ExecutionHistory | Active loop | 0 before; measured per-call in artifact attempt | Call IDs and evidence link results | Preserve pair structure |
| Tool results | host return, V2 SQLite/GZIP, Core spillover | Previously potentially large / lossy old-result replacement | 0 baseline; explicit actual totals in failed integration record | UI preview differs from provider payload | Scoped Artifact preview and read/search |
| Memory | `storage/memory.py` | Relevant local desktop recall only, max 5 rows / 1,800 UTF-8 bytes | 0 fixture | Exact active duplicate memories rejected; Core memory disabled | Preserve scope/untrusted wrapper |
| Wiki | Wiki files/index, native search/read | On-demand tool output | 0 fixture | Not wholesale startup injection | Keep on demand |
| Attachments | `attachment_store.py`, original file and extraction records | Relevant excerpt; source reference | 0 fixture | Consumed copy removed after successful scoped read | Existing document pipeline preserved |
| Prior task / chats | `past_chats.py`, context archive | Explicit search; current conversation excluded | 0 | Max 3 relevant past hits; source reference | Reuse |
| Output / safety reserve | `context_budget.py` | Request limit / budget gate | Ordinary 8,192 + 4,096; experiment 16,384 + 4,096 | Not extra input tokens | 118,784 / 110,592 input budgets |

In the ordinary fixture, schemas dominated the **rough** baseline (877 vs system 491). In the long 104K Phase 01 case, synthetic user input dominated. In the unsuccessful Phase 02 multi-step run, accumulated assistant history and high-effort generation dominated later requests. No universal claim that tools always dominate is warranted.

`activity_privacy._MAX_LEN`, execution metadata previews, and Wiki history previews cap display text at 2,000 characters. They do not establish a universal 2,000-character native result cap. Per-tool terminal tails, file max_bytes, document page limits and privacy ceilings can still omit content **before** the new Artifact boundary; the store cannot restore bytes the source tool never returned.
