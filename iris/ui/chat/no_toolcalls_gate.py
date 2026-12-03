"""Model picker capability warning; no request classification."""
from __future__ import annotations


# SelectionGate copy (picker confirm)
SELECTION_TITLE = "도구 호출 미지원"
SELECTION_BADGE = "NO TOOLS"
SELECTION_BODY = (
    "이 모델은 도구 호출을 지원하지 않습니다. "
    "파일 쓰기·실행·검색·위키 도구가 동작하지 않습니다."
)
SELECTION_HINT = (
    "에이전트 사용(웹검색·스킬·MCP·파일/위키)에 도구가 필요합니다. "
    "그래도 선택하시겠습니까?"
)

def selection_gate_required(supports_tools: bool) -> bool:
    """supports_tools=false 이면 피커 confirm 필수."""
    return not bool(supports_tools)


def selection_gate_copy() -> dict[str, str]:
    return {
        "title": SELECTION_TITLE,
        "badge": SELECTION_BADGE,
        "body": SELECTION_BODY,
        "hint": SELECTION_HINT,
    }
