from types import SimpleNamespace
import pytest

from iris.benchmark.native_driver import NativeStepDriver

TOOLS = [{'function': {'name': name}} for name in ('lookup', 'bad')]


def test_single_turn_capture_keeps_every_native_submission_without_another_model_call():
    session = SimpleNamespace(task={}, cancelled=False, on_response=None, on_request=None,
                              internal_tool_calls=[], budget=SimpleNamespace(
                                  remaining_seconds=lambda: 3, before_tool=lambda: None))
    def iris(python, handler):
        session.on_response({'choices': [{'message': {'tool_calls': [{'id': 'batch', 'function': {
            'name': 'tool_call', 'arguments': 'native batch envelope'}}]}}]})
        for value in (2, 1):
            assert handler('lookup', {'id': value})['execution'] == 'not_performed'
        session.on_request()
        assert session.cancelled
        raise RuntimeError('benchmark session closed')
    session.iris = iris
    driver = NativeStepDriver(session, 'unused')
    try:
        response = driver.next([{'role': 'user', 'content': 'question'}], TOOLS, capture_only=True)
        calls = response['choices'][0]['message']['tool_calls']
        assert [c['function']['arguments'] for c in calls] == ['{"id": 2}', '{"id": 1}']
        assert len({c['id'] for c in calls}) == 2
        assert [c['outcome'] for c in session.internal_tool_calls] == ['submission_only'] * 2
    finally:
        driver.close()
    assert session.on_request is None


def test_official_tool_result_returns_to_the_same_native_turn():
    observed = []
    session = SimpleNamespace(task={}, cancelled=False, on_response=None,
                              budget=SimpleNamespace(remaining_seconds=lambda: 3))

    def iris(python, handler):
        session.on_response({"choices": [{"message": {"tool_calls": [{"id": "a", "function": {
            "name": "lookup", "arguments": '{"id":3}'}}]}}]})
        observed.append(handler("lookup", {"id": 3}))
        session.on_response({"choices": [{"message": {"content": "raw final"}}]})
        return {"answer": "done"}
    session.iris = iris
    driver = NativeStepDriver(session, "unused")
    first = [{"role": "system", "content": "policy"}, {"role": "user", "content": "question"}]
    calls = driver.next(first, TOOLS)["choices"][0]["message"]["tool_calls"]
    result = driver.next(first + [{"role": "assistant", "tool_calls": calls},
                                 {"role": "tool", "tool_call_id": calls[0]['id'], "content": '{"value": 7}'}], TOOLS)
    driver.close()
    assert result["choices"][0]["message"]["content"] == "done"
    assert observed == [{"value": 7}]
    assert session.task["history"] == first[:-1]


def test_native_callbacks_are_dispatched_in_actual_execution_order():
    observed = []
    session = SimpleNamespace(task={}, cancelled=False, on_response=None,
                              budget=SimpleNamespace(remaining_seconds=lambda: 3))
    calls = [{"id": str(i), "function": {"name": "lookup", "arguments": '{"id":%d}' % i}}
             for i in (1, 2)]
    def iris(python, handler):
        session.on_response({"choices": [{"message": {"tool_calls": calls}}]})
        observed.append(handler("lookup", {"id": 2}))
        observed.append(handler("lookup", {"id": 1}))
        session.on_response({"choices": [{"message": {"content": "done"}}]})
        return {"answer": "done"}
    session.iris = iris
    driver = NativeStepDriver(session, "unused")
    first = [{"role": "user", "content": "question"}]
    call2 = driver.next(first, TOOLS)['choices'][0]['message']['tool_calls']
    assert len(call2) == 1 and call2[0]['function']['arguments'] == '{"id": 2}'
    history = first + [{'role': 'assistant', 'tool_calls': call2},
                      {'role': 'tool', 'tool_call_id': call2[0]['id'], 'content': '"two"'}]
    call1 = driver.next(history, TOOLS)['choices'][0]['message']['tool_calls']
    assert len(call1) == 1 and call1[0]['function']['arguments'] == '{"id": 1}'
    assert call1[0]['id'] != call2[0]['id']
    driver.next(history + [{'role': 'assistant', 'tool_calls': call1},
        {'role': 'tool', 'tool_call_id': call1[0]['id'], 'content': '"one"'}], TOOLS)
    driver.close()
    assert observed == ["two", "one"]


def test_official_driver_can_end_a_malformed_tool_turn_and_start_next_user_turn():
    session = SimpleNamespace(task={}, cancelled=False, on_response=None,
                              budget=SimpleNamespace(remaining_seconds=lambda: 3))
    def iris(python, handler):
        if session.task['prompt'] == 'first':
            session.on_response({"choices": [{"message": {"tool_calls": [{"id": "a",
                "function": {"name": "bad", "arguments": '{}'}}]}}]})
            handler('bad', {})
        else:
            session.on_response({"choices": [{"message": {"content": "done"}}]})
            return {"answer": "done"}
    session.iris = iris
    driver = NativeStepDriver(session, "unused")
    driver.next([{"role": "user", "content": "first"}], TOOLS)
    response = driver.next([{"role": "user", "content": "second"}], TOOLS)
    driver.close()
    assert response['choices'][0]['message']['content'] == 'done'


def test_native_rejected_tool_is_not_dispatched_to_the_official_environment():
    session = SimpleNamespace(task={}, cancelled=False, on_response=None,
                              budget=SimpleNamespace(remaining_seconds=lambda: 3))
    def iris(python, handler):
        for name in ('tool_search', 'tool_describe', 'user_only_tool'):
            session.on_response({'choices': [{'message': {'tool_calls': [{'id': 'x',
                'function': {'name': name, 'arguments': '{}'}}]}}]})
        assert handler('user_only_tool', {})['ok'] is False
        session.on_response({'choices': [{'message': {'content': 'done'}}]})
        return {'answer': 'done'}
    session.iris = iris
    driver = NativeStepDriver(session, 'unused')
    assert driver.next([{'role': 'user', 'content': 'question'}], TOOLS)['choices'][0]['message']['content'] == 'done'
    driver.close()


@pytest.mark.parametrize('capture_only', [False, True])
def test_native_validation_rejects_malformed_bridge_before_official_dispatch(capture_only):
    session = SimpleNamespace(task={}, cancelled=False, on_response=None,
                              budget=SimpleNamespace(remaining_seconds=lambda: 3))
    def iris(python, handler):
        session.on_response({'choices': [{'message': {'tool_calls': [{'id': 'bad', 'function': {
            'name': 'tool_call', 'arguments': '{"calls":[{"name":"lookup","arguments":"555-123-2002"}]}'}}]}}]})
        # Native validation rejected this envelope; no business-tool callback occurs.
        session.on_response({'choices': [{'message': {'content': 'validation failed'}}]})
        return {'answer': 'validation failed'}
    session.iris = iris
    driver = NativeStepDriver(session, 'unused')
    try:
        response = driver.next([{'role': 'user', 'content': 'question'}], TOOLS, capture_only=capture_only)
        assert not response['choices'][0]['message'].get('tool_calls')
        assert response['choices'][0]['message']['content'] == 'validation failed'
    finally:
        driver.close()


def test_native_normalized_arguments_come_from_dispatch_not_the_model_envelope():
    session = SimpleNamespace(task={}, cancelled=False, on_response=None,
                              budget=SimpleNamespace(remaining_seconds=lambda: 3))
    observed = []
    def iris(python, handler):
        session.on_response({'choices': [{'message': {'tool_calls': [{'id': 'raw', 'function': {
            'name': 'tool_call', 'arguments': '{"name":"lookup","arguments":"{\\"id\\":3}"}'}}]}}]})
        observed.append(handler('lookup', {'id': 3}))
        session.on_response({'choices': [{'message': {'content': 'done'}}]})
        return {'answer': 'done'}
    session.iris = iris
    driver = NativeStepDriver(session, 'unused')
    history = [{'role': 'user', 'content': 'question'}]
    calls = driver.next(history, TOOLS)['choices'][0]['message']['tool_calls']
    assert calls[0]['function'] == {'name': 'lookup', 'arguments': '{"id": 3}'}
    driver.next(history + [{'role': 'assistant', 'tool_calls': calls},
        {'role': 'tool', 'tool_call_id': calls[0]['id'], 'content': '{"value":7}'}], TOOLS)
    driver.close()
    assert observed == [{'value': 7}]
