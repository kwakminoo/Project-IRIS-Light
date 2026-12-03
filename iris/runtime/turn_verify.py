"""Display structured Host validation without interpreting assistant prose."""
from dataclasses import dataclass


@dataclass(frozen=True)
class TurnEvidence:
    assistant: str
    model_report: dict | None = None
    host_validation: dict | None = None


@dataclass(frozen=True)
class VerifyResult:
    display: str
    actions: tuple[str, ...]
    suppress_voice_followup: bool
    suppress_followthrough: bool = True


def verify_turn(evidence: TurnEvidence) -> VerifyResult:
    validation = evidence.host_validation or {}
    failed = bool(validation.get("errors"))
    status = validation.get("model_status")
    display = evidence.assistant
    if failed:
        display += "\n\n[IRIS: 실행 증거 검증 실패. 작업별 검증 결과를 확인해 주세요.]"
    return VerifyResult(display, ("display",), failed or status in {
        "partial", "failed", "blocked", "cancelled", "needs_user_input"})
