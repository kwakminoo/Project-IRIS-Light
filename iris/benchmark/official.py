"""CLI worker in the separate evaluator environment. No paid model clients are used."""
from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import json
import sys
from pathlib import Path

from .core import atomic_json
from .datasets import supported_category


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def prepare(sources, output):
    output.mkdir(parents=True, exist_ok=True)
    rows = jsonl(sources / "ifeval/instruction_following_eval/data/input_data.jsonl")
    atomic_json(output / "ifeval.json", [{"id": str(r["key"]), "category": r["instruction_id_list"][0],
                "prompt": r["prompt"], "tools": [], "private": r} for r in rows])
    from bfcl_eval.model_handler.utils import convert_to_tool
    from bfcl_eval.constants.enums import ModelStyle
    from bfcl_eval.constants.type_mappings import GORILLA_TO_OPENAPI
    from bfcl_eval.constants.category_mapping import ALL_CATEGORIES
    from bfcl_eval.utils import load_dataset_entry
    bfcl = []
    for category in ALL_CATEGORIES:
        for row in load_dataset_entry(category, include_prereq=False):
            supported = supported_category("bfcl", category)
            bfcl.append({"id": row["id"], "category": category,
                         "prompt": "official BFCL task",
                         "messages": row.get("question", [[]])[0],
                         "tools": convert_to_tool(row["function"], GORILLA_TO_OPENAPI, ModelStyle.OPENAI_COMPLETIONS)
                         if supported and row.get("function") else [], "private": row})
    atomic_json(output / "bfcl.json", bfcl)
    from tau2.run import get_tasks
    tau = []
    for domain in ("airline", "retail", "telecom"):
        for task in get_tasks(domain):
            tau.append({"id": domain + ":" + task.id, "category": domain, "prompt": "official interactive scenario",
                        "tools": [], "private": task.model_dump(mode="json")})
    atomic_json(output / "tau2.json", tau)
    from datasets import load_dataset
    repository = "princeton-nlp/SWE-bench_Verified"
    revision = 'c104f840cc67f8b6eec6f759ebc8b2693d585d4a'
    dataset = load_dataset(repository, revision=revision, split="test")
    atomic_json(output / "swebench.json", [{"id": r["instance_id"], "category": r["repo"],
                "prompt": r["problem_statement"], "tools": [], "private": dict(r)} for r in dataset])
    manifest = {"swebench_dataset": {"repository": repository, "revision": revision}, "files": {}}
    for p in sorted(output.glob("*.json")):
        if p.name != "manifest.json":
            manifest["files"][p.name] = {"sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                                         "count": len(json.loads(p.read_text(encoding="utf-8")))}
    atomic_json(output / "manifest.json", manifest)
    return manifest


def score(request):
    benchmark, row, response = request["benchmark"], request["row"], request["response"]
    if benchmark == "ifeval":
        sys.path.insert(0, str(Path(request["sources"]) / "ifeval"))
        from instruction_following_eval import evaluation_lib as evaluator
        inp = evaluator.InputExample(**row["private"])
        answers = {inp.prompt: response["answer"]}
        strict = evaluator.test_instruction_following_strict(inp, answers)
        loose = evaluator.test_instruction_following_loose(inp, answers)
        return {"score": {"prompt_strict": int(strict.follow_all_instructions),
                          "prompt_loose": int(loose.follow_all_instructions),
                          "instruction_strict_correct": sum(strict.follow_instruction_list),
                          "instruction_loose_correct": sum(loose.follow_instruction_list),
                          "instruction_count": len(strict.follow_instruction_list)},
                "official": {"strict": dataclasses.asdict(strict), "loose": dataclasses.asdict(loose)},
                "success": strict.follow_all_instructions}
    raise ValueError("official evaluator unavailable for " + benchmark)


def main():
    request = json.load(sys.stdin)
    with contextlib.redirect_stdout(sys.stderr):
        if request["action"] == "prepare":
            result = prepare(Path(request["sources"]), Path(request["output"]))
        elif request["action"] == "score":
            result = score(request)
        elif request["action"] == "tau2":
            from .tau2_adapter import run
            from .providers import local_network_only
            with local_network_only():
                result = run(request)
        elif request["action"] == "bfcl":
            from bfcl_eval.utils import make_json_serializable
            from .bfcl_adapter import run
            from .providers import local_network_only
            with local_network_only():
                result = make_json_serializable(run(request))
        elif request["action"] == "swebench":
            from .swe_adapter import run
            result = run(request)
        else:
            raise ValueError("unknown evaluator operation")
    if request.get("workspace"):
        atomic_json(Path(request["workspace"]) / "official-result.json", result)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
