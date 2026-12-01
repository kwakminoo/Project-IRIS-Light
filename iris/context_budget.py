"""Shared Phase 01 input-budget arithmetic for GUI and Qt-free Sidecar."""

PRUNE_AT = 0.60
COMPACT_AT = 0.80
TARGET_AFTER_COMPACT = 0.70


def generation_reserve(window: int) -> int:
    return min(8192, max(64, window // 4))


def safety_margin(window: int) -> int:
    return max(32, window // 32)


def input_budget(window: int, schema_tokens: int = 0) -> int:
    return max(0, window - generation_reserve(window) - safety_margin(window) - schema_tokens)
