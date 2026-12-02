"""Pinned BFCL V4 drivers, native schemas, execution environments and checkers."""
import copy
import dataclasses
import json
import os
import time
import ast
from pathlib import Path

from .providers import LocalSession
from .native_driver import NativeStepDriver
from .core import tool_result_ok


def validate_execution(call, allowed):
    """The official virtual environment uses eval; permit only literal tool arguments."""
    node = ast.parse(call, mode="eval").body
    if not isinstance(node, ast.Call) or ast.unparse(node.func) not in allowed:
        raise ValueError("tool error: function is outside the task grant")
    for keyword in node.keywords:
        if keyword.arg is None:
            raise ValueError("tool error: argument expansion is not allowed")
    for value in [*node.args, *(k.value for k in node.keywords)]:
        ast.literal_eval(value)


def run(request):
    from openai.types.chat import ChatCompletion
    from bfcl_eval.constants.enums import Language, ReturnFormat
    from bfcl_eval.constants.model_config import MODEL_CONFIG_MAPPING
    from bfcl_eval.model_handler.api_inference.openai_completion import OpenAICompletionsHandler
    from bfcl_eval.model_handler import base_handler
    from bfcl_eval.model_handler.utils import parse_prompt_variation_params
    from bfcl_eval.eval_checker.eval_runner import (
        _evaluate_single_ast_entry, _evaluate_single_relevance_entry, _evaluate_single_multi_turn_entry,
        _evaluate_single_agentic_entry)
    from bfcl_eval.utils import load_dataset_entry, load_ground_truth_entry, populate_initial_settings_for_memory_test_cases

    row, category = request["row"], request["row"]["category"]
    if category.startswith("web_search") or category == "memory_vector":
        return {"score": None, "success": False, "error":
                "environment: official web search requires external services; vector memory requires unprovisioned encoder weights"}
    entries = {e["id"]: e for e in load_dataset_entry(category)}
    entry = entries[row["id"]]
    prerequisites = [entries[i] for i in entry.get("depends_on", [])]
    if category.startswith("memory"):
        populate_initial_settings_for_memory_test_cases([*prerequisites, entry], Path(request["workspace"]) / "memory")
    fc = category != "format_sensitivity"
    model_name = "iris-benchmark-FC" if fc else "iris-benchmark-Prompt"
    sample = next(iter(MODEL_CONFIG_MAPPING.values()))
    MODEL_CONFIG_MAPPING[model_name] = dataclasses.replace(sample, underscore_to_dot=True, is_fc_model=fc)
    os.environ["OPENAI_API_KEY"] = "local-unused"
    os.environ["OPENAI_BASE_URL"] = "http://127.0.0.1:1/v1"
    session = LocalSession({"prompt": "official BFCL task", "tools": [], "profile": request["profile"],
                            "base_url": request["base_url"]}, Path(request["workspace"]))
    session.external_tools = True
    driver = NativeStepDriver(session, request["engine_python"])

    class Handler(OpenAICompletionsHandler):
        def decode_execute(self, result, has_tool_call_tag):
            calls = super().decode_execute(result, has_tool_call_tag)
            for call in calls:
                validate_execution(call, self.allowed_functions)
            return calls

        def generate_with_backoff(self, **kwargs):
            started = time.monotonic()
            messages = [m.model_dump(exclude_none=True) if hasattr(m, "model_dump") else m for m in kwargs["messages"]]
            tools = kwargs.get("tools", [])
            response = (session.complete(messages, tools) if request["track"] == "B"
                        else driver.next(messages, tools, capture_only=fc and not category.startswith(('memory', 'multi_turn'))))
            return ChatCompletion(**response), time.monotonic() - started

    handler = Handler("gpt-oss:20b", 1.0, model_name, fc)
    handler.allowed_functions = {f["name"] for e in [*prerequisites, entry] for f in e.get("function", [])}
    handler.allowed_functions.update(f["name"] for functions in entry.get("missed_function", {}).values() for f in functions)
    original = base_handler.execute_multi_turn_func_call

    def execute(func_call_list, *args, **kwargs):
        for _ in func_call_list:
            session.budget.before_tool()
        value = original(func_call_list, *args, **kwargs)
        for call, output in zip(func_call_list, value[0]):
            session.tool_calls.append({"name": call.split("(", 1)[0], "arguments": call,
                                      "ok": tool_result_ok(output), "result": output})
        return value

    base_handler.execute_multi_turn_func_call = execute
    result = {"score": None, "success": False}
    try:
        result["prerequisites"] = []
        for prerequisite in prerequisites:
            output, _ = handler.inference(copy.deepcopy(prerequisite), include_input_log=False, exclude_state_log=True)
            result["prerequisites"].append({"id": prerequisite["id"], "response": output})
        model_result, _ = handler.inference(copy.deepcopy(entry), include_input_log=False, exclude_state_log=True)
        driver.close()
        result["response"] = model_result
        # Evaluation data is opened only after the model is done.
        if "relevance" in category:
            value = _evaluate_single_relevance_entry(handler, row["id"], model_result, entry, model_name, category)
        else:
            answers = load_ground_truth_entry(category)
            if category == "format_sensitivity":
                entries = load_dataset_entry(category)
                answer = answers[next(i for i, e in enumerate(entries) if e["id"] == row["id"])]["ground_truth"]
            else:
                answer = next(a["ground_truth"] for a in answers if a["id"] == row["id"])
            if category.startswith("memory"):
                value = _evaluate_single_agentic_entry(handler, row["id"], model_result, answer, entry, model_name, category)
            elif category.startswith("multi_turn"):
                value = _evaluate_single_multi_turn_entry(handler, row["id"], model_result, answer, entry, model_name, category)
            else:
                language = Language.JAVA if category == "simple_java" else Language.JAVASCRIPT if category == "simple_javascript" else Language.PYTHON
                return_format, tag = ReturnFormat(language.value), False
                grading_entry = next(e for e in load_dataset_entry(category, include_prereq=False,
                    include_language_specific_hint=False) if e['id'] == row['id'])
                if category == "format_sensitivity":
                    config = parse_prompt_variation_params(row["id"].split(":")[1])
                    return_format, tag = ReturnFormat(config[0]), config[1]
                value = _evaluate_single_ast_entry(handler, row["id"], model_result, answer, grading_entry, model_name,
                                                   category, language, return_format, tag)
        result.update(score={"accuracy": int(value["valid"])}, success=value["valid"], official=value)
    except Exception as exc:
        result["error"] = str(exc)
    finally:
        driver.close()
        base_handler.execute_multi_turn_func_call = original
    result.update(calls=session.calls, tools=session.tool_calls, internal_tool_calls=session.internal_tool_calls,
                  submitted_call_count=len(driver.submitted_calls))
    return result
