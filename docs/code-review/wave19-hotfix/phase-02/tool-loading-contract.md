# Tool loading contract

`assemble_iris_model_tools` emits `get_state` (when granted), relevant native/service schemas, and the existing `tool_search`, `tool_describe`, `tool_call` bridge when needed. It no longer expands the ambient set or inserts a catalog merely because context exceeds 16K. Identical registry/order/request produces stable ordering.

Explicit exact names remain eager. Independent email, calendar, web, Wiki, file and code/test domains accumulate for mixed requests. Existing memory, skill, routine, vision, Todo and delegation selection remains. An exact short continuation includes up to three recent user requests. Keyword selection is only a convenience; the entire allowed deferred snapshot remains searchable and describable.

Search failure can be recovered with capability keywords or an exact `tool_describe` name. The PDF extraction description now includes PDF/document so that capability search finds it. No schema or action rename was necessary.

Search/describe cannot invent authority. Underlying native dispatch still verifies binding fingerprint, canonical action, session/workspace/turn and unique call identity; the normal host policy and argument checks apply. `artifact_read` additionally verifies ownership and the original action's current grant. Direct non-agent Speak invocation fails with `trusted_runtime_required` because it lacks the Engine's snapshot.

Contracts for 132 pre-existing native names and their argument schemas are retained (see generated manifest for exact count). `artifact_read` is one additive native tool, normally deferred and discoverable. The bridge schemas are unchanged. No external MCP standard or cloud tool-search API was imposed on local GPT-OSS.
