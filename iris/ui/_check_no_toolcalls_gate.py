"""Model capability warning has no natural-language task classification."""
from iris.ui.chat.no_toolcalls_gate import selection_gate_required, selection_gate_copy


def main():
    assert selection_gate_required(False)
    assert not selection_gate_required(True)
    assert selection_gate_copy()["badge"] == "NO TOOLS"
    print("no_toolcalls_gate ok")


if __name__ == "__main__":
    main()
