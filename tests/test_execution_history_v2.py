"""Execution History V2 contracts; synthetic data and temporary stores only."""

import pytest

from iris.storage.execution_history import _safe


def test_safe_text_is_not_a_preview():
    text = "가😀a" * 1000
    assert _safe({"text": text})["text"] == text


def test_safe_list_is_not_limited_to_fifty():
    values = list(range(100))
    assert _safe({"items": values})["items"] == values


def test_hf2_ind_privacy_01_unlabelled_key():
    secret = "sk-" + "SYNTHETIC0123456789" * 3
    assert secret not in str(_safe({"text": "result " + secret}))


def test_sanitized_detail_and_reasoning_do_not_mutate_request():
    from copy import deepcopy
    from iris.storage.execution_privacy import sanitize

    request = {"messages": [{"role": "assistant", "reasoning_content": "HIDDEN",
                            "content": [{"type": "thinking", "thinking": "HIDDEN"},
                                        {"type": "text", "text": "visible"}]}],
               "command": "python -V", "arguments": '{"apiKey":"HIDDEN","query":"safe"}',
               "text": "before <think>HIDDEN</think> after"}
    before = deepcopy(request)
    payload, metadata = sanitize(request)
    assert request == before
    assert "HIDDEN" not in str(payload)
    assert "visible" in str(payload) and payload["command"] == "python -V"
    assert metadata["masked"] and metadata["storage_status"] == "redacted"


def test_limits_are_explicit_and_unicode_safe():
    from iris.storage.execution_privacy import FIELD_BYTES, SCAN_BYTES, sanitize

    payload, meta = sanitize({"text": "😀" * (FIELD_BYTES // 4 + 10)})
    assert payload["text"].encode("utf-8") == b"\xf0\x9f\x98\x80" * (FIELD_BYTES // 4)
    assert meta["truncated"] and meta["fields"]["/text"]["original_length"] > len(payload["text"])
    payload, meta = sanitize({"text": "a" * (SCAN_BYTES + 1)})
    assert meta["omission_reason"] == "inspection_limit_exceeded"
    assert len(payload["text"]) < 100


@pytest.mark.parametrize("length", [1999, 2000, 2001, 10000, 100000])
@pytest.mark.parametrize("character", ["a", "한", "😀"])
def test_required_string_boundaries(length, character):
    from iris.storage.execution_privacy import sanitize
    text = character * length
    safe, meta = sanitize({"nested": [{"text": text}]})
    assert safe["nested"][0]["text"] == text
    assert meta["fields"]["/nested/0/text"]["original_length"] == length
    assert not meta["truncated"]


@pytest.mark.parametrize("count", [49, 50, 51, 100])
def test_required_list_boundaries(count):
    assert _safe({"items": [{"value": i} for i in range(count)]})["items"] == [{"value": i} for i in range(count)]


@pytest.mark.parametrize("secret", ["sk-" + "a" * 30, "ghp_" + "b" * 30,
    "Bearer synthetic", "password='synthetic'", "person@example.invalid", "010-1234-5678",
    r"C:\Users\Private\file.txt", "/home/private/file", "AKIA1234567890ABCDEF"])
def test_sensitive_text_never_survives_in_code_or_terminal(secret):
    import json
    from iris.storage.execution_privacy import sanitize
    safe, meta = sanitize({"code": "print('" + secret + "')", "nested": {"stdout": secret}, "arguments": json.dumps({"body": secret})})
    assert secret not in json.dumps([safe, meta], ensure_ascii=False)
    assert meta["masked"]


def test_safe_json_escaping_over_budget_preserves_prefix():
    from iris.storage.execution_privacy import sanitize, FIELD_BYTES
    safe, meta = sanitize({"text": "\x00" * FIELD_BYTES})
    assert safe.get("text") and safe["text"].startswith("\x00")
    assert meta["truncated"] and not meta["omission_reason"]


def test_observer_enabled_failure_cannot_break_provider():
    from iris.storage.execution_privacy import observe_request
    def observer(*args):
        raise AssertionError("must not be invoked")
    observer.enabled = lambda: (_ for _ in ()).throw(OSError("synthetic"))
    observe_request(observer, {"text": "safe"})


def test_capture_redaction_remains_visible_after_storage_sanitization():
    from iris.storage.execution_privacy import sanitize
    safe, first = sanitize({"content": "api_key=synthetic"})
    second, metadata = sanitize({"payload": safe, "capture_metadata": first})
    assert "synthetic" not in str(second)
    assert metadata["masked"]


def test_sensitive_keys_and_uninspectable_binary_are_not_retained():
    from iris.storage.execution_privacy import sanitize
    safe, meta = sanitize({"api_key=SYNTHETIC": "value", "messages": [{"role": "user", "images": ["SYNTHETIC-IMAGE"]}]})
    assert "SYNTHETIC" not in str((safe, meta))
    assert meta["masked"] and meta["omission_reason"]


def test_unknown_types_cycles_and_deep_values_are_explicit():
    from iris.storage.execution_privacy import sanitize
    cyclic = []
    cyclic.append(cyclic)
    for payload, reason in [({"file": b"private"}, "unsupported_value"),
                            ({"cycle": cyclic}, "cyclic_value"),
                            ({"messages": [{"content": [{"type": "image_url", "data": "private"}]}]}, "unsupported_content")]:
        safe, meta = sanitize(payload)
        assert "private" not in str(safe)
        assert meta["omission_reason"] == reason
