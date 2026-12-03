from iris.engine.tool_surface import assemble_iris_model_tools


def _schema(name: str, description: str) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": {}},
        },
    }


def test_compact_prompt_keeps_explicit_get_state_token_visible():
    tools = [
        _schema("get_state", "Read current Iris state"),
        _schema("todo_list", "List todos"),
        _schema("search_files", "Find files"),
        _schema("local_read_file", "Read local file"),
    ]
    visible, _, _ = assemble_iris_model_tools(
        tools,
        context_length=4096,
        user_message="Use Iris get_state first, then verify todo_evidence.token for completion.",
    )
    names = {row["function"]["name"] for row in visible}
    assert "get_state" in names


def test_compact_surface_has_get_state_ambient_visibility():
    tools = [
        _schema("get_state", "Read current Iris state"),
        _schema("search_files", "Find files"),
        _schema("local_read_file", "Read local file"),
    ]
    visible, _, _ = assemble_iris_model_tools(
        tools,
        context_length=4096,
        user_message="Summarize this session.",
    )
    names = {row["function"]["name"] for row in visible}
    assert "get_state" in names


def test_compact_todo_intent_keeps_get_state_ambient():
    tools = [
        _schema("get_state", "Read current Iris state"),
        _schema("todo_list", "List todos"),
        _schema("search_files", "Find files"),
    ]
    visible, _, _ = assemble_iris_model_tools(
        tools,
        context_length=4096,
        user_message="Use Iris todo_list operation=upsert to create one Todo.",
    )
    names = {row["function"]["name"] for row in visible}
    assert "get_state" in names
    assert "tool_search" in names
