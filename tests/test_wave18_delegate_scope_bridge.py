"""The host must carry a child grant ceiling into its sidecar turn."""

import io
import json
from types import SimpleNamespace

from iris.engine.runtime import Engine
from iris.engine.types import CancelToken, ChatTranscript, EngineHome, InternalSidecar, StatelessTurn
from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget


def test_delegate_turn_sends_host_grant_ceiling(tmp_path):
    engine = Engine(InternalSidecar(EngineHome(tmp_path)))
    stream = io.StringIO()
    turn = StatelessTurn(
        ChatTranscript.parse([{"role": "user", "content": "search"}]),
        IrisAgentInferenceTarget(model="local-test", provider="custom"),
        CancelToken(),
        allowed_actions=frozenset({"local.search_files"}),
    )
    engine._write_turn(SimpleNamespace(stdin=stream), turn)
    assert json.loads(stream.getvalue())["allowed_actions"] == ["local.search_files"]
