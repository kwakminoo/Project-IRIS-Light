from types import SimpleNamespace

from iris.engine.types import EngineError, EngineErrorCode
from iris.ui.window.main_window import MainWindow


def test_unverified_completion_does_not_land_model_success_claim():
    landed = []
    window = SimpleNamespace(
        _conversation_id=2,
        _land_assistant_db=lambda _turn, body, *, cid: landed.append(body) or cid,
    )
    slot = SimpleNamespace(conversation_id=1, pending_partial="I ran the command and it succeeded.")
    error = EngineError(EngineErrorCode.COMPLETION_UNVERIFIED, "missing shell.run").user_message

    MainWindow._land_failed_turn(window, "turn", error, slot)

    assert len(landed) == 1
    assert landed[0].startswith("[IRIS System Error]")
    assert "I ran the command" not in landed[0]
    assert slot.pending_partial == ""
