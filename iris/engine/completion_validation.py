"""Model-owned task status and read-only verification of Host execution records."""

from pathlib import Path

def validate_completion(report, evidence: list[dict], *, session_id: str, turn_id: str) -> dict:
    """Evidence is the runtime's private list, never a model-provided payload."""
    outcome = {"model_status": None, "verification_status": "unreported",
               "verified_completed": False, "tasks": [], "errors": []}
    if report is None:
        return outcome
    from iris.infrastructure.speak_capability import REPORT_SCHEMA
    from jsonschema import Draft202012Validator
    errors = list(Draft202012Validator(REPORT_SCHEMA).iter_errors(report))
    if errors:
        return {**outcome, "verification_status": "invalid",
                "errors": [f"invalid_report_field:{'.'.join(map(str, error.path))}" for error in errors]}
    outcome["model_status"] = report["status"]
    ids = set()
    used_evidence = set()
    external = False
    for task in report["tasks"]:
        errors = []
        if task["id"] in ids:
            errors.append("duplicate_task_id")
        ids.add(task["id"])
        if task["external"]:
            external = True
            if not task["action"] or task["action"] in {"todo.manage", "clarify.manage", "delegate.manage"}:
                errors.append("execution_action_required")
            if task["status"] == "completed" and not task["evidence"]:
                errors.append("missing_evidence")
        elif task["action"] or task["evidence"]:
            errors.append("non_execution_task_has_execution_fields")
        for ref in task["evidence"]:
            identity = tuple(ref[key] for key in ("execution_id", "tool_call_id", "request_id"))
            if identity in used_evidence:
                errors.append("evidence_already_used")
            used_evidence.add(identity)
            matches = [row for row in evidence if all(row.get(key) == value for key, value in ref.items())]
            if len(matches) != 1:
                errors.append("unknown_or_ambiguous_evidence")
                continue
            row = matches[0]
            if row.get("source") != "host" or row.get("session_id") != session_id or row.get("turn_id") != turn_id:
                errors.append("evidence_scope_mismatch")
            elif row.get("action") != task["action"]:
                errors.append("evidence_action_mismatch")
            elif row.get("verified") is not True:
                errors.append(row.get("error") or "execution_unverified")
            elif "result" in row:
                error = execution_result_error(row["action"], row["args"], row["result"], mcp_source=row["mcp_source"])
                if error:
                    errors.append(error)
        outcome["tasks"].append({"id": task["id"], "model_status": task["status"],
            "verification_status": "unverified" if errors else "verified" if task["external"] and task["evidence"] else "not_required",
            "errors": errors})
        outcome["errors"].extend({"task_id": task["id"], "code": code} for code in errors)
    if report["status"] == "completed" and (report["remaining"] or report["needs_user_input"]
            or any(task["status"] != "completed" for task in report["tasks"])):
        outcome["errors"].append({"code": "inconsistent_completed_status"})
    outcome["verification_status"] = "unverified" if outcome["errors"] else "verified" if external else "not_required"
    outcome["verified_completed"] = report["status"] == "completed" and external and not outcome["errors"]
    return outcome


def execution_result_error(action: str, args: dict, result: dict, *, mcp_source: str = "") -> str:
    """Check typed handler results; prose/log labels are never success evidence."""
    payload = result.get("data", result.get("result", {}))
    payload = payload if isinstance(payload, dict) else {}
    if result.get("ok") is not True:
        return str(result.get("error_code") or result.get("error") or "execution_failed")
    if mcp_source:
        if result.get("source") != mcp_source or result.get("status") != "ok" or payload.get("isError") is True:
            return "mcp_result_unverified"
    elif result.get("action") != action or result.get("status") != "success":
        return "execution_result_unverified"
    if payload.get("ok") is False:
        return "execution_failed"
    if payload.get("status") in {"partial", "failed", "cancelled", "denied", "needs_input", "running", "queued", "pending", "timed_out"}:
        return "execution_not_completed"
    if action in {"shell.run", "project.run"}:
        if type(payload.get("exit_code")) is not int or payload["exit_code"] != 0 or payload.get("timed_out"):
            return "process_exit_unverified"
        if action == "shell.run" and payload.get("command") != args.get("command"):
            return "command_mismatch"
    if action in {"project.write_file", "project.replace_in_file", "project.write_image_code", "note.export_pdf"}:
        path = Path(str(payload.get("path") or ""))
        if not path.is_file():
            return "file_missing"
        if action == "note.export_pdf":
            from iris.knowledge.pdf_export import verify_pdf_file
            if not verify_pdf_file(path).get("ok"):
                return "pdf_unverified"
        elif payload.get("content_match") is not True:
            return "file_content_unverified"
        elif action == "project.write_file":
            from iris.system.project_ops import utf8_content_matches
            if not isinstance(args.get("content"), str) or not utf8_content_matches(path, args["content"]):
                return "file_content_mismatch"
    if action == "email.send" and (payload.get("sent") is not True or not payload.get("message_id")):
        return "email_delivery_unverified"
    if action == "wiki.import_pages" and payload.get("failed") != 0:
        return "batch_execution_incomplete"
    return ""
