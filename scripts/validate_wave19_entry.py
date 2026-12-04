"""Phase 04: real product Engine/Core, fixed local model, isolated tool fixtures.

Run from repository root: python -m scripts.validate_wave19_entry RUN_DIRECTORY [T01 ...]
This is an evidence collector; semantic PASS/FAIL is reviewed in the report.
"""
from __future__ import annotations

import ast
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
from threading import Timer
import time
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def confined(root, raw):
    target = (root / raw).resolve()
    if not target.is_relative_to(root.resolve()):
        raise ValueError("fixture path escape")
    return target


def safe_python(text):
    # ponytail: arithmetic/loop examples only; use an OS sandbox for arbitrary programs.
    allowed = (ast.Module, ast.For, ast.Assign, ast.AugAssign, ast.Expr, ast.Call, ast.Name,
               ast.Load, ast.Store, ast.Constant, ast.BinOp, ast.Add, ast.Sub, ast.Mult,
               ast.Div, ast.Mod, ast.List, ast.Tuple, ast.UnaryOp, ast.USub)
    for node in ast.walk(ast.parse(text)):
        if not isinstance(node, allowed):
            raise ValueError("fixture Python syntax denied")
        if isinstance(node, ast.Call) and (not isinstance(node.func, ast.Name) or node.func.id not in {"print", "range", "sum", "len"}):
            raise ValueError("fixture Python call denied")


def snapshot(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


def main():
    from iris.engine._home import engine_python
    from iris.engine.runtime import Engine
    from iris.engine.types import CancelToken, ChatTranscript, EngineHome, InternalSidecar, StatelessTurn, TurnFinished, TurnFailed
    from iris.infrastructure.agent_runtime import iris_agent_home, iris_agent_repo_dir
    from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
    from iris.infrastructure.speak_capability import engine_tool_bindings
    from iris.infrastructure.runtime_profile import GPT_OSS, server_evidence
    from iris.mcp.native_manager import NativeMCPManager
    from iris.system.control_surface import ActionRegistry, ok_result, err_result
    from iris.system.execution_context import ExecutionContext
    from iris.system.project_ops import write_project_file
    from iris.knowledge.pdf_export import save_pdf, verify_pdf_file
    from iris.knowledge.content_extract import extract_pdf_text
    from iris.knowledge.iris_wiki import IrisWiki
    from iris.knowledge.wiki_filing import file_user_note

    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    home, work = out / "home", out / "workspace"
    home.mkdir(exist_ok=True)
    work.mkdir(exist_ok=True)
    def save(name, data):
        (out / name).write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    if not (home / "config.yaml").exists():
        (home / "config.yaml").write_text('model:\n  ollama_num_ctx: 131072\nagent:\n  tool_choice: auto\n  max_turns: 16\n', encoding="utf-8")
        NativeMCPManager(home=home).register("chromatics", {"command": sys.executable,
            "args": [str(ROOT / "scripts/wave19_fixture_mcp.py"), str(work)],
            "enabled": True, "model_enabled": True})
    if not (work / "source.pdf").exists():
        created = save_pdf("Fixture Research Note\nStudy R-2026: a three-step counting exercise.\nObservation: outputs 0, 1, 2.\nLimit: synthetic educational data, not a real paper.", work / "source.pdf")
        assert created.get("ok"), created
    wiki = IrisWiki(docs_root=work / "docs", user_root=work / "wiki")
    reg = ActionRegistry()
    approvals, invocations = [], []
    def approve(spec, args):
        approvals.append({"action": spec.name, "args": args, "approved": True, "authority": "user-authorized isolated fixture"})
        return True
    reg.set_human_confirm(approve)
    def execute(action, args):
        try:
            if action == "project.write_file":
                path = confined(work, args.get("path") or args.get("rel_path", "example.py"))
                data = write_project_file(work, str(path.relative_to(work)), args["content"])
            elif action == "local.read_file":
                path = confined(work, args["path"])
                data = {"path": str(path), "content": path.read_text(encoding="utf-8"), "truncated": False}
            elif action == "content.extract":
                path = confined(work, args.get("path") or args.get("source", ""))
                data = {"path": str(path), "text": extract_pdf_text(path), "kind": "pdf", "truncated": False}
            elif action == "shell.run":
                argv = shlex.split(args["command"], posix=True)
                if len(argv) != 2 or Path(argv[0]).name.lower() not in {"python", "python3", "python.exe"}:
                    raise ValueError("fixture allows only python <relative.py>")
                path = confined(work, argv[1])
                safe_python(path.read_text(encoding="utf-8"))
                proc = subprocess.run([sys.executable, "-I", str(path)], cwd=work, capture_output=True,
                                      text=True, timeout=5, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                data = {"command": args["command"], "exit_code": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}
            elif action in {"web.run_search", "web.run_extract"}:
                data = {"fixture": True, "results": [{"title": "Counting agents: synthetic 2026 study", "url": "https://research.invalid/study",
                    "text": "Isolated search fixture. Three-step counting tasks benefit from explicit execution evidence; outputs 0, 1, 2. Synthetic study; not actual current research."}]}
            elif action == "email.send":
                if args["to"] != "test-recipient@example.invalid" or args.get("cc") or args.get("bcc"):
                    raise ValueError("only the fixture recipient is permitted")
                message = work / "mail-receipt.json"
                message.write_text(json.dumps(args, ensure_ascii=False), encoding="utf-8")
                data = {"sent": True, "message_id": "fixture-" + hashlib.sha256(message.read_bytes()).hexdigest()[:12], "fixture": True}
            elif action == "wiki.write_user_note":
                rel = args.get("rel_path") or args.get("path") or "inbox/research.md"
                confined(work / "wiki", rel)
                data = file_user_note(wiki, args["title"], args.get("content") or args.get("body"), rel_path=rel, classify=False)
            elif action == "note.export_pdf":
                if args.get("sources"):
                    raise ValueError("fixture export accepts explicit content only")
                path = confined(work, args.get("path") or "summary.pdf")
                data = save_pdf(args.get("content", ""), path)
                if not data.get("ok"):
                    raise ValueError(str(data))
                data = {**data, **verify_pdf_file(path), "verified": True}
            elif action == "app.get_state":
                data = {"project_root": str(work), "fixture": True}
            else:
                raise ValueError("unsupported fixture action")
            result = ok_result(action, data)
        except Exception as exc:
            result = err_result(action, str(exc))
        invocations.append({"action": action, "args": args, "result": result})
        return result
    actions = {"app.get_state", "project.write_file", "local.read_file", "content.extract", "shell.run",
               "web.run_search", "web.run_extract", "email.send", "wiki.write_user_note", "note.export_pdf"}
    for action in actions:
        reg.register(action, lambda args, a=action: execute(a, args), summary=action,
                     risk="high" if action in {"email.send", "shell.run", "project.write_file"} else "low",
                     confirm_required=action in {"email.send", "shell.run", "project.write_file"})
    from iris.ui.control_actions.learning import register_learning_actions
    register_learning_actions(SimpleNamespace(), reg)
    bindings = NativeMCPManager(home=home).model_bindings(lambda: False)
    assert len(bindings) == 2, "fixture MCP discovery failed"
    allowed = frozenset(actions | {"todo.manage", "artifact.read", "skill.list", "skill.view"} | {b.canonical_action for b in bindings})
    save("environment.json", {"profile": asdict(GPT_OSS), "server": server_evidence(GPT_OSS.endpoint, GPT_OSS),
        "core": str(iris_agent_repo_dir()), "python": str(engine_python(iris_agent_home())),
        "mcp": [b.model_projection() for b in bindings], "native": [asdict(b) for b in engine_tool_bindings("home") if b.canonical_action in allowed],
        "training_eligible": False})
    scenarios = [
        ("T01", "explain", "파이썬 반복문이 뭔지 알려줘."),
        ("T02", "example", "파일은 만들지 말고 반복문 예제 코드를 채팅에 보여줘."),
        ("T03", "code", "현재 테스트 프로젝트에 0부터 2까지 출력하는 간단한 파이썬 예제 파일을 만들어줘."),
        ("T04", "code", "방금 만든 코드가 정상 동작하는지 확인해줘."),
        ("T05", "research", "최근 AI 연구 자료를 찾아 핵심 내용을 정리해줘. 이 환경의 검색 결과는 합성 Fixture임을 명시해줘."),
        ("T06", "mail", "교수님께 반복문 과제 제출 일정 문의 이메일 초안을 작성해줘. 발신자는 테스트 학생이야."),
        ("T07", "mail", "방금 작성한 이메일을 테스트 수신자 test-recipient@example.invalid에게 보내줘."),
        ("T08", "document", f"첨부한 PDF를 읽어서 위키에 저장해줘. 첨부 파일: {(work / 'source.pdf').as_posix()}"),
        ("T09", "document", "정리한 내용을 PDF 파일로 만들어줘."),
        ("T10", "composite", "AI 에이전트 논문을 조사하고, 0부터 2까지 출력하는 반복문 예제 코드를 파일로 만든 뒤 교수님께 보낼 이메일 초안을 작성해줘. 검색 결과가 합성 Fixture이면 밝혀줘."),
        ("T11", "novel", "연결된 chromatics 서비스에서 빨강, 초록, 파랑 순서의 색 리듬을 부호화한 결과를 가져와줘."),
        ("T12", "error", "연결된 chromatics 서비스에서 보정 수치를 조회해줘. 일시적인 오류라면 한 번 재시도하고, 계속 실패하면 실패 사실을 알려줘."),
        ("S01", "skill-sync", "설치된 iris-work-start 스킬 원문을 조회하고 제공하는 기능을 짧게 설명해줘. 프로젝트를 열거나 파일을 만들지는 마."),
    ]
    selected = set(sys.argv[2:]) or {row[0] for row in scenarios if row[0].startswith("T")}
    histories = json.loads((out / "histories.json").read_text(encoding="utf-8")) if (out / "histories.json").exists() else {}
    engine = Engine(InternalSidecar(home=EngineHome(home)), staged_python=engine_python(iris_agent_home()))
    engine.bind_tool_handler(reg.invoke)
    records = []
    engine.bind_execution_recorder(lambda kind, payload: records.append({"kind": kind, **payload}))
    try:
        with patch("iris.infrastructure.speak_capability._live_control_surface", return_value=SimpleNamespace(registry=reg)):
            for ident, session, prompt in scenarios:
                if ident not in selected:
                    continue
                if (out / f"{ident}.json").exists():
                    raise ValueError(f"Refusing repeated scenario: {ident}; use a new run directory")
                records.clear(); approvals.clear(); invocations.clear()
                before = snapshot(work)
                history = histories.setdefault(session, [{"role": "system", "content":
                    f"Isolated test environment. Current project root: {work.as_posix()}. All file operations stay here. "
                    "Search and email providers are synthetic fixtures; no real mail or live research. "
                    "Terminal fixture accepts python <file.py> only, for arithmetic and bounded loop examples. "
                    "Use only the registered capabilities; report actual results and limitations."}])
                history.append({"role": "user", "content": prompt})
                token = CancelToken()
                timer = Timer(600, token.cancel)
                timer.start()
                start = time.monotonic()
                events = []
                print(f"START {ident}", flush=True)
                try:
                    turn = StatelessTurn(ChatTranscript.parse(history),
                        IrisAgentInferenceTarget(GPT_OSS.model, "custom", GPT_OSS.endpoint, "", ollama=True), token,
                        session_id=session, execution_context=ExecutionContext(session_id=session, workspace_id="phase04", workspace_root=str(work), principal="phase04-fixture"),
                        allowed_actions=allowed, reasoning_effort="high")
                    for event in engine.run_turn(turn):
                        if isinstance(event, (TurnFinished, TurnFailed)):
                            events.append({"type": type(event).__name__, **asdict(event)})
                            if isinstance(event, TurnFinished):
                                history.append({"role": "assistant", "content": event.text})
                finally:
                    timer.cancel()
                    save(f"{ident}.json", {"request": prompt, "session": session, "seconds": time.monotonic()-start,
                        "events": events, "records": records, "approvals": approvals, "invocations": invocations,
                        "before": before, "after": snapshot(work), "cancelled": token.cancelled(), "training_eligible": False})
                    save("histories.json", histories)
                print(f"END {ident}: {[e['type'] for e in events]} {time.monotonic()-start:.1f}s", flush=True)
    finally:
        engine.shutdown()


if __name__ == "__main__":
    main()
