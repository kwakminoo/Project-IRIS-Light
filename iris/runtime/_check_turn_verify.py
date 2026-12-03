"""Structured completion presentation self-check."""
from iris.runtime.turn_verify import TurnEvidence, verify_turn


def main():
    for text in ("작성했습니다", "완료했습니다", "계속할까요", "이어서 진행하겠습니다"):
        assert verify_turn(TurnEvidence(text)).display == text
    result = verify_turn(TurnEvidence("완료했습니다", host_validation={"errors": [{"code": "missing_evidence"}]}))
    assert result.suppress_voice_followup
    assert result.actions == ("display",)
    print("turn_verify ok")


if __name__ == "__main__":
    main()
