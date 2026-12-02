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
