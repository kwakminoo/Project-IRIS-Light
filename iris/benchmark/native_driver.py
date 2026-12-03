"""Let an official turn driver execute tools while the real IRIS loop waits for their results."""
import json
import queue
import threading
import copy
import uuid


class NativeStepDriver:
    def __init__(self, session, engine_python):
        self.session, self.engine_python = session, engine_python
        self.responses, self.replies = queue.Queue(), {}
        self.tool_response = None
        self.final_response = None
        self.thread = None
        self.pending = 0
        self.submitted_calls = []

    def next(self, messages, tools, *, capture_only=False):
        if self.pending and messages[-1].get('role') == 'user':
            self.close()
            self.session.cancelled = False
            self.responses, self.replies = queue.Queue(), {}
            self.pending = 0
        if self.pending:
            replies = []
            for message in reversed(messages):
                if message.get("role") != "tool":
                    break
                replies.append(message)
            if len(replies) != self.pending:
                raise RuntimeError("official driver did not return every native tool result")
            for message in replies:
                reply = message.get('content', '')
                try:
                    reply = json.loads(reply)
                except (TypeError, json.JSONDecodeError):
                    pass
                self.replies[message['tool_call_id']].put(reply)
        else:
            if self.thread is not None:
                self.thread.join(timeout=self.session.budget.remaining_seconds())
                if self.thread.is_alive():
                    raise TimeoutError("IRIS final-turn shutdown timed out")
            user_index = max(i for i, m in enumerate(messages) if m.get("role") == "user")
            if user_index != len(messages) - 1:
                raise ValueError("new native turn must end with the current user's message")
            self.session.task.update(prompt=messages[-1]["content"], history=messages[:-1], tools=tools)
            self.final_response = None
            self.tool_response = None
            self.submitted_calls = []
            submission_sent = False
            def finish_submission():
                nonlocal submission_sent
                if self.submitted_calls and not submission_sent:
                    response = copy.deepcopy(self.tool_response)
                    response['choices'][0]['message']['tool_calls'] = self.submitted_calls[:]
                    self.responses.put(response)
                    submission_sent = True
                    self.session.cancelled = True
            # AST evaluation submits a batch; receipts never reach another model request.
            self.session.on_request = finish_submission if capture_only else None
            def publish(response):
                calls = response['choices'][0]['message'].get('tool_calls') or []
                if calls:
                    self.tool_response = copy.deepcopy(response)
                else:
                    self.final_response = response
            self.session.on_response = publish

            def tool_result(name, args):
                if name not in {t['function']['name'] for t in tools} or not isinstance(args, dict):
                    return {'ok': False, 'error': 'tool error: invalid native task grant or arguments'}
                if self.tool_response is None:
                    raise RuntimeError('native adapter received a tool event without a model response')
                call_id = 'native_' + uuid.uuid4().hex
                response = copy.deepcopy(self.tool_response)
                response['choices'][0]['message']['tool_calls'] = [{'id': call_id, 'type': 'function',
                    'function': {'name': name, 'arguments': json.dumps(args)}}]
                if capture_only:
                    self.session.budget.before_tool()
                    call = response['choices'][0]['message']['tool_calls'][0]
                    self.submitted_calls.append(call)
                    self.session.internal_tool_calls.append({**call, 'outcome': 'submission_only'})
                    return {'execution': 'not_performed'}
                replies = self.replies[call_id] = queue.Queue()
                # Publish only actual native dispatch; rejected envelopes stay inside the IRIS loop.
                self.responses.put(response)
                while not self.session.cancelled:
                    try:
                        value = replies.get(timeout=min(.2, self.session.budget.remaining_seconds()))
                        self.replies.pop(call_id, None)
                        return value
                    except queue.Empty:
                        continue
                raise RuntimeError("benchmark session closed")

            def execute():
                try:
                    result = self.session.iris(self.engine_python, tool_result)
                    if capture_only and self.submitted_calls:
                        finish_submission()
                        return
                    if self.final_response is None:
                        raise RuntimeError('native adapter ended without a final model response')
                    response = copy.deepcopy(self.final_response)
                    response['choices'][0]['message']['content'] = result['answer']
                    self.responses.put(response)
                except BaseException as exc:
                    self.responses.put(exc)

            self.thread = threading.Thread(target=execute, daemon=True)
            self.thread.start()
        try:
            response = self.responses.get(timeout=self.session.budget.remaining_seconds())
        except queue.Empty:
            raise TimeoutError('IRIS task time budget exceeded while waiting for native response') from None
        if isinstance(response, BaseException):
            raise response
        self.pending = len(response["choices"][0]["message"].get("tool_calls") or [])
        return response

    def close(self):
        self.session.cancelled = True
        if self.thread is not None:
            self.thread.join(timeout=15)
            if self.thread.is_alive():
                raise TimeoutError("IRIS task worker failed to close")
        self.session.on_request = None
