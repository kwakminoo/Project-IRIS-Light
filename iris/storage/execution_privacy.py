"""Bounded, non-mutating projection for execution records and legacy reads."""

from __future__ import annotations

import json
import math
import re
import uuid

FIELD_BYTES = 1024 * 1024
EVENT_BYTES = 4 * FIELD_BYTES
SCAN_BYTES = 8 * FIELD_BYTES
_COUNTS = {"inputtokens", "outputtokens", "generatedtokens", "reasoningtokens", "cachedtokens", "totaltokens", "maxgenerationtokens", "maxtokens"}
_FLAGS = {"reasoningtokensseparable", "tokenlimitexceeded", "tokenlimitreached"}
_SECRET_KEY = re.compile(r"password|passwd|secret|token|credential|apikey|authorization|cookie|privatekey|accesskey|headers|^env$")
_REASONING_KEYS = {"reasoning", "thinking", "reasoningcontent", "reasoningdetails", "encryptedcontent", "redactedthinking", "signature"}
_BINARY_KEYS = {"images", "image", "imageurl", "inputaudio", "audio", "filedata", "b64json", "base64", "bytes"}
_LABEL = re.compile(r"(?i)(?:password|passwd|secret|token|api[_-]?key|authorization|cookie|bearer|private[_-]?key)[\s\"']*[:= ]")
_CREDENTIAL = re.compile(r"(?i)(?:sk-[a-z0-9_-]{12,}|(?:gh[pousr]_|github_pat_)[a-z0-9_]{12,}|xox[baprs]-[a-z0-9-]{12,}|(?:AKIA|ASIA)[A-Z0-9]{16}|AIza[a-z0-9_-]{20,}|eyJ[a-z0-9_-]{8,}\.[a-z0-9_-]{8,}\.[a-z0-9_-]{8,}|-----BEGIN [^-]*PRIVATE KEY-----)")
_PERSONAL = re.compile(r"(?i)(?:(?<![\w.+-])[\w.+-]{1,128}@[\w.-]{1,256}\.[a-z]{2,24}|[a-z]:\\|\\\\|/users/|/home/|\b\d{6}[- ]?[1-4]\d{6}\b|(?<!\w)(?:\+\d{1,3}[- .]?)?\d{2,4}[- .]\d{3,4}[- .]\d{4}(?!\w)|\b(?:\d{1,3}\.){3}\d{1,3}\b)")
_THINK = re.compile(r"(?is)<(?:think|thinking|reasoning|reasoning_scratchpad|analysis)\b[^>]*>.*?(?:</(?:think|thinking|reasoning|reasoning_scratchpad|analysis)\s*>|$)")
_SAFE_CONTENT_TYPES = {"text", "input_text", "output_text", "message", "function_call", "function_call_output", "tool_use", "tool_result"}


def observe_request(observer, payload):
    """Direct clients call this immediately before sending their immutable request."""
    try:
        if observer is None or not getattr(observer, "enabled", lambda: True)():
            return
        safe, metadata = sanitize(payload)
        observer("model_input", {"request_id": uuid.uuid4().hex, "payload": safe,
                                 "capture_stage": "http_request_body", "capture_metadata": metadata})
    except Exception:
        return  # A recording failure must not change the Provider call.


def sanitize(value):
    fields = {}
    state = {"scanned": 0, "nodes": 0, "remaining": EVENT_BYTES - 65536,
             "masked": False, "truncated": False, "omission_reason": None}
    seen = set()

    def mark(path, original, stored, reason=None, unit="characters"):
        if len(fields) < 256:
            fields[path] = {"original_length": original, "stored_length": stored, "unit": unit, "reason": reason}

    def omit(path, reason, original=None, unit="characters"):
        state["omission_reason"] = state["omission_reason"] or reason
        mark(path, original, 0, reason, unit)
        return "[withheld: " + reason + "]"

    def visit(item, path="", key="", depth=0):
        state["nodes"] += 1
        if depth > 32 or state["nodes"] > 50000 or state["scanned"] > SCAN_BYTES:
            return omit(path, "inspection_limit_exceeded", len(item) if isinstance(item, (str, list, dict)) else None)
        normalized = re.sub(r"[^a-z0-9]", "", key.casefold())
        if normalized in _BINARY_KEYS:
            return omit(path, "unsupported_content")
        if normalized in _COUNTS:
            return item if item is None or type(item) is int and item >= 0 else None
        if normalized in _FLAGS:
            return item if item is None or type(item) is bool else None
        if normalized != "reasoningeffort" and (normalized in _REASONING_KEYS or _SECRET_KEY.search(normalized)):
            state["masked"] = True
            mark(path, len(item) if isinstance(item, str) else None, 0, "sensitive_field")
            return "[withheld]"
        if normalized == "arguments" and isinstance(item, str):
            if len(item) > SCAN_BYTES:
                return omit(path, "inspection_limit_exceeded", len(item))
            try:
                return visit(json.loads(item), path, "", depth + 1)
            except (ValueError, RecursionError):
                return omit(path, "unstructured_arguments", len(item))
        if isinstance(item, str):
            original = len(item)
            if original > SCAN_BYTES:
                return omit(path, "inspection_limit_exceeded", original)
            data = item.encode("utf-8", errors="replace")
            state["scanned"] += len(data)
            if state["scanned"] > SCAN_BYTES:
                return omit(path, "inspection_limit_exceeded", original)
            cleaned = _THINK.sub("[withheld: reasoning]", item)
            if cleaned != item:
                state["masked"] = True
            if _LABEL.search(cleaned) or _CREDENTIAL.search(cleaned) or _PERSONAL.search(cleaned):
                state["masked"] = True
                mark(path, original, 0, "sensitive_text")
                return "[withheld: sensitive text]"
            data = cleaned.encode("utf-8", errors="replace")
            budget = max(0, min(FIELD_BYTES, state["remaining"]))
            truncated = len(data) > budget
            if truncated:
                state["truncated"] = True
                cleaned = data[:budget].decode("utf-8", errors="ignore")
            encoded_size = len(json.dumps(cleaned, ensure_ascii=False).encode("utf-8"))
            if encoded_size > state["remaining"]:
                low, high = 0, len(cleaned)
                while low < high:
                    middle = (low + high + 1) // 2
                    if len(json.dumps(cleaned[:middle], ensure_ascii=False).encode("utf-8")) <= state["remaining"]:
                        low = middle
                    else:
                        high = middle - 1
                cleaned = cleaned[:low]
                encoded_size = len(json.dumps(cleaned, ensure_ascii=False).encode("utf-8"))
                truncated = state["truncated"] = True
            state["remaining"] -= encoded_size + 16
            mark(path, original, len(cleaned), "size_limit_exceeded" if truncated else ("reasoning_removed" if cleaned != item else None))
            return cleaned
        if isinstance(item, (dict, list)):
            if id(item) in seen:
                return omit(path, "cyclic_value")
            if len(item) > 50000:
                return omit(path, "inspection_limit_exceeded", len(item), "items")
            if isinstance(item, dict):
                content_type = item.get("type")
                if isinstance(content_type, str) and ("thinking" in content_type or "reasoning" in content_type):
                    state["masked"] = True
                    mark(path, None, 0, "reasoning_content")
                    return "[withheld: reasoning]"
                if isinstance(content_type, str) and ("/messages/" in path or "/input/" in path) and content_type not in _SAFE_CONTENT_TYPES:
                    return omit(path, "unsupported_content")
            seen.add(id(item))
            try:
                if isinstance(item, list):
                    out = []
                    for i, v in enumerate(item):
                        if state["remaining"] < 512:
                            state["truncated"] = True
                            break
                        state["remaining"] -= 32
                        out.append(visit(v, f"{path}/{i}", "", depth + 1))
                    mark(path, len(item), len(out), "size_limit_exceeded" if len(out) < len(item) else None, unit="items")
                    return out
                out = {}
                for i, (k, v) in enumerate(item.items()):
                    if state["remaining"] < 4096:
                        state["truncated"] = True
                        mark(path, len(item), len(out), "size_limit_exceeded", "items")
                        break
                    if not isinstance(k, str) or len(k) > 256 or _LABEL.search(k) or _CREDENTIAL.search(k) or _PERSONAL.search(k):
                        state["masked"] = True
                        out[f"withheld_key_{i}"] = omit(path, "unsupported_key")
                        continue
                    if k.startswith("_iris_"):
                        continue
                    state["scanned"] += len(k.encode("utf-8"))
                    state["remaining"] -= len(json.dumps(k, ensure_ascii=False).encode("utf-8")) + 32
                    out[k] = visit(v, f"{path}/{k}", k, depth + 1)
                return out
            finally:
                seen.remove(id(item))
        if item is None or type(item) in (bool, int) or type(item) is float and math.isfinite(item):
            return item
        return omit(path, "unsupported_value")

    safe = visit(value)
    captured = safe.get("capture_metadata") if isinstance(safe, dict) else None
    if isinstance(captured, dict):
        state["masked"] |= captured.get("masked") is True
        state["truncated"] |= captured.get("truncated") is True
        if captured.get("omission_reason"):
            state["omission_reason"] = state["omission_reason"] or "upstream_omission"
    try:
        encoded = json.dumps(safe, ensure_ascii=False, allow_nan=False).encode("utf-8")
        if len(encoded) > EVENT_BYTES:
            # ponytail: excessive structural overhead omits the event rather than emitting broken JSON.
            safe = {"omitted": "event_limit_exceeded"}
            state["omission_reason"] = "event_limit_exceeded"
            encoded = json.dumps(safe).encode()
    except (TypeError, ValueError, OverflowError):
        safe, encoded = {"omitted": "unsupported_value"}, b"{}"
        state["omission_reason"] = "unsupported_value"
    status = "omitted" if state["omission_reason"] else "truncated" if state["truncated"] else "redacted" if state["masked"] else "complete"
    return safe, {"schema_version": 2, "training_eligible": False, "storage_status": status,
                  "masked": state["masked"], "truncated": state["truncated"],
                  "omission_reason": state["omission_reason"], "original_length": None,
                  "stored_length": len(encoded), "length_unit": "utf8_bytes", "fields": fields,
                  "field_metadata_limit_reached": len(fields) == 256}
