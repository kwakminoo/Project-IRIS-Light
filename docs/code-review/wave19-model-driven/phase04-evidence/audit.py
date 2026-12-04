"""Recount the Phase 01 selected function inventory and compare installed sources."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent


def functions(path):
    found = {}
    if not path.exists():
        return found
    def walk(node, prefix=""):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = prefix + child.name
                if not isinstance(child, ast.ClassDef):
                    found[name] = child
                walk(child, name + ".")
            else:
                walk(child, prefix)
    walk(ast.parse(path.read_text(encoding="utf-8-sig")))
    return found


def main():
    import sys
    sys.path.insert(0, str(ROOT))
    from iris.infrastructure.agent_runtime import iris_agent_repo_dir, iris_agent_home
    from iris.infrastructure.runtime_profile import GPT_OSS, runtime_snapshot
    from iris.infrastructure.ollama_client import OllamaClient
    from iris.system.iris_agent_install import verify_owned_core_source
    source = (OUT.parent / "01_RULE_BASED_AUDIT.md").read_text(encoding="utf-8")
    inventory = source.split("## 9. 함수 및 판단식 명세")[1].split("## 10.")[0]
    entries = re.findall(r"\| \[([^\]:]+\.py):(\d+)\][^|]+\| ([\w.]+) \| (\d+) / (\d+) \|", inventory)
    assert len(entries) == 185, len(entries)
    cache = {path: functions(ROOT / path) for path, *_ in entries}
    rows = []
    for path, line, name, predicates, leaves in entries:
        node = cache[path].get(name)
        rows.append({"path": path, "qualified_name": name, "before_line": int(line),
            "before_predicates": int(predicates), "before_leaves": int(leaves),
            "after_line": node.lineno if node else None, "definition_removed": node is None})
    sections = re.split(r"(?m)^### (R\d+) — ([^\n]+)\n", source)
    rules = []
    for i in range(1, len(sections), 3):
        ident, category, body = sections[i:i+3]
        rules.append({"id": ident, "category": category.split(" / P")[0].replace(" / KEEP", ""),
            "conditions": re.findall(r"(?m)^- (R\d+-C\d+): (.+)$", body),
            "functions": re.findall(r"\[([^\]:]+\.py):\d+\][^\n]*? — ([\w.]+)", body.split("판단 조건:")[0])})
    assert len(rules) == 72
    assert sum(len(r["conditions"]) for r in rules) == 214
    slot = iris_agent_repo_dir()
    paths = subprocess.check_output(["git", "ls-files", "vendor/iris-agent-core"], cwd=ROOT, text=True).splitlines()
    differences = []
    for raw in paths:
        rel = Path(raw).relative_to("vendor/iris-agent-core")
        a, b = ROOT / raw, slot / rel
        if not b.is_file() or a.read_bytes().replace(b"\r\n", b"\n") != b.read_bytes().replace(b"\r\n", b"\n"):
            differences.append(str(rel))
    runtime = runtime_snapshot(OllamaClient(GPT_OSS.endpoint.removesuffix("/v1"), timeout_sec=10), GPT_OSS)
    result = {"head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "selected_functions": len(rows), "definitions_removed": sum(r["definition_removed"] for r in rows),
        "definitions_retained": sum(not r["definition_removed"] for r in rows),
        "historical_predicates": sum(r["before_predicates"] for r in rows),
        "rule_categories": dict(Counter(r["category"] for r in rules)),
        "rows": rows, "rules": rules, "slot": str(slot), "home": str(iris_agent_home()),
        "core_files_compared": len(paths), "normalized_core_differences": differences,
        "manifest_version": verify_owned_core_source(slot)["version"], "runtime": runtime,
        "source_hashes": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [ROOT / "iris/engine/_sidecar_main.py", ROOT / "iris/engine/runtime.py",
                      ROOT / "iris/ui/chat/skill_mcp_dialogs.py", ROOT / "iris/benchmark/providers.py",
                      ROOT / "iris/benchmark/agent_worker.py", ROOT / "iris/benchmark/native_driver.py"]}}
    (OUT / "static-runtime-audit.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k not in {"rows", "rules", "source_hashes"}}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
