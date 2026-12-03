"""Shared Phase 01 input-budget arithmetic for GUI and Qt-free Sidecar."""

PRUNE_AT = 0.60
COMPACT_AT = 0.80
TARGET_AFTER_COMPACT = 0.70


def generation_reserve(window: int) -> int:
    return min(16384 if window >= 131072 else 8192, max(64, window // 4))


def safety_margin(window: int) -> int:
    return max(32, window // 32)


def input_budget(window: int, schema_tokens: int = 0, *, generation_tokens: int | None = None) -> int:
    reserve = generation_reserve(window) if generation_tokens is None else generation_tokens
    return max(0, window - reserve - safety_margin(window) - schema_tokens)


def context_breakdown(messages: list[dict], estimate, *, protocol: str = '') -> dict[str, int]:
    """Partition the same estimator's total; mixed-message subparts remain estimates."""
    totals = dict.fromkeys(('system', 'protocol', 'user', 'history', 'task_state', 'attachment', 'memory', 'result'), 0)
    latest = max((i for i, row in enumerate(messages) if row.get('role') == 'user'), default=-1)
    for index, row in enumerate(messages):
        text, role = row.get('content'), row.get('role')
        text = text if isinstance(text, str) else ''
        if text.startswith(('IRIS compacted conversation reference', 'IRIS active task state')):
            category = 'task_state'
        elif text.startswith('IRIS active artifact references') or role == 'tool':
            category = 'result'
        elif text.startswith(('IRIS retrieved memory', 'IRIS retrieved Wiki')):
            category = 'memory'
        else:
            category = 'system' if role == 'system' else 'user' if index == latest else 'history'
        parts = [(category, text)]
        if role == 'system' and protocol and protocol in text:
            parts = [('system', text.replace(protocol, '', 1)), ('protocol', protocol)]
        elif '\n\nIRIS supplied attachment data' in text:
            question, marker, body = text.partition('\n\nIRIS supplied attachment data')
            parts = [(category, question), ('attachment', marker+body)]
        count = estimate([row])
        weights = [estimate([{'role': role, 'content': body}]) for _, body in parts]
        remaining = count
        for i, ((key, _), weight) in enumerate(zip(parts, weights)):
            amount = count * weight // max(1, sum(weights)) if i < len(parts)-1 else remaining
            totals[key] += amount
            remaining -= amount
    # Estimators may round per batch or include a single reply prefix.
    largest = max(totals, key=totals.get)
    totals[largest] += estimate(messages) - sum(totals.values())
    return totals
