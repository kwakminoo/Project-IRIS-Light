# Official references and adopted boundaries

Reviewed 2026-12-02. These are product-specific capabilities, not one international agent standard. Only the relevant design ideas are applied to the existing local loop.

- [OpenAI Tool Search](https://developers.openai.com/api/docs/guides/tools-tool-search): defer definitions and expose needed tools. IRIS retains its own existing search/describe/native bridge, not the hosted API.
- [OpenAI Compaction](https://developers.openai.com/api/docs/guides/compaction): separate active context from long-running state. IRIS does not emulate encrypted compaction items; it preserves source references and refuses unsafe history loss.
- [OpenAI Prompt Caching](https://developers.openai.com/api/docs/guides/prompt-caching): keep reusable prefixes stable and report actual cache usage. Caching does not increase local context capacity.
- [Anthropic Tool Search](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool): keep the full catalog external and load needed definitions. IRIS already has the relevant structure.
- [Anthropic Programmatic Tool Calling](https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling) and [tool context management](https://platform.claude.com/docs/en/agents-and-tools/tool-use/manage-tool-context): reduce unnecessary result traffic. No new model-generated executor or sandbox is needed for this fix.
- [Anthropic Context Editing](https://platform.claude.com/docs/en/build-with-claude/context-editing): manage old result context independently of original results. IRIS saves retrievable output instead of directing mutations to rerun.
- [Claude Code context/auto compaction](https://code.claude.com/docs/en/how-claude-code-works) and [subagent isolation](https://code.claude.com/docs/en/sub-agents): bounded active work and separate contexts are useful; no new multi-agent architecture was introduced.
- [MCP Tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) and [MCP Resources](https://modelcontextprotocol.io/specification/2025-11-25/server/resources): discovery/execution and resource access are distinct. Local Artifact IDs are an IRIS contract, not a claim of MCP-resource compliance.

Primary local implementation references: pinned Ollama `llm/llama_server.go` (`cache_prompt: true`); installed/vendor Core `agent/system_prompt.py`, `agent/tool_executor.py`, `tools/tool_result_storage.py`; existing IRIS tool bridge, execution store and Todo ledger. Existing public implementation examples in the linked official tool documentation inform the design; no upstream architecture was copied wholesale.
