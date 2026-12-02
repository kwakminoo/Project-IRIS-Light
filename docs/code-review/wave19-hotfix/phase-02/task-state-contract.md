# Task and conversation state contract

No new task-management system. Existing `TurnTodoStore` owns task/item IDs, content (goal/constraints), status, dependency IDs, expected action, turn/session identity and host-attested completion evidence. It persists atomic session JSON; completed proofs remain historical after reload and cannot mint fresh completion authorization.

The existing conversation DB retains original user constraints, decisions and file/verification discussion. Active `chat_context_state` holds base/cutoff/summary with source message IDs; compaction refuses to shorten a source it cannot preserve. Reset changes only active context, not original chat or execution history. This phase removes the Sidecar's separate unconditional old-pair deletion.

Artifact records add structured source execution ID, tool-call ID, action, status, exit code and output ID. These link to existing execution records and Todo evidence; they are not duplicated into a new universal Task object. Modified paths/verification details remain in the original source result and existing evidence detail. There is no automatic semantic extractor that can claim every constraint/file was normalized into typed fields.

`todo_list operation=list` is the existing retrieval interface; request-specific loading makes it visible for Todo requests and exact names. User continuations inherit recent user intent for tool selection, while original constraints stay in active history. No entire Todo archive is injected into every request. Scope and completion proof checks are unchanged.

Validation reloads a completed edit with a preserved billing-file constraint and Artifact reference, then verifies the pending test's dependency and expected action. Conversation regression checks preserve source IDs and original messages. Long-duration model constraint retention remains a separate GPU/stress gate, not implied by this persistence test.
