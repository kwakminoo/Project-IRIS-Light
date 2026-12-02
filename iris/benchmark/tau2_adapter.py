"""Official Tau2 orchestrator, user simulator and scoring with a local-only model boundary."""
import json
import traceback
from pathlib import Path
from functools import partial

from .providers import LocalSession
from .native_driver import NativeStepDriver
from .core import tool_result_ok


def run(request):
    import litellm
    from tau2.agent import llm_agent
    from tau2.user import user_simulator
    from tau2.data_model.message import AssistantMessage, ToolCall
    from tau2.data_model.tasks import Task
    from tau2.utils import llm_utils
    from tau2.evaluator import evaluator_nl_assertions
    import tau2.run as official_run

    def deny_external(*args, **kwargs):
        raise RuntimeError('official evaluator requires an unconfigured model; external access blocked')
    litellm.completion = llm_utils.completion = deny_external
    row = request['row']
    work = Path(request['workspace'])
    base = {'prompt': 'official Tau2 interaction', 'tools': [], 'profile': request['profile'],
            'base_url': request['base_url']}
    agent = LocalSession(base.copy(), work / 'agent')
    simulator = LocalSession(base.copy(), work / 'simulator')
    judge = LocalSession(base.copy(), work / 'judge')
    agent.external_tools = True
    driver = NativeStepDriver(agent, request['engine_python'])
    active_role = 'environment'

    def local_generate(model, messages, tools=None, call_name=None, **kwargs):
        nonlocal active_role
        roles = {'agent_response': agent, 'user_simulator_response': simulator,
                 'communicate_info_eval': judge, 'nl_assertions_eval': judge,
                 'classify_authentication': judge}
        if call_name not in roles:
            raise RuntimeError('official evaluator requested unconfigured model role: ' + str(call_name))
        active = roles[call_name]
        active_role = 'agent' if active is agent else 'simulator' if active is simulator else 'judge'
        history = llm_utils.to_litellm_messages(messages)
        schemas = [t.openai_schema for t in tools or []]
        response = (driver.next(history, schemas) if active is agent and request['track'] == 'C'
                    else active.complete(history, schemas))
        message = response['choices'][0]['message']
        if not message.get('content') and not message.get('tool_calls'):
            if response['choices'][0].get('finish_reason') == 'length':
                raise RuntimeError('generation budget exhausted before a final response')
            raise RuntimeError('model output empty; official simulator requires content or tool calls')
        return AssistantMessage(role='assistant', content=message.get('content'),
            tool_calls=[ToolCall(id=c['id'], name=c['function']['name'],
                                arguments=json.loads(c['function']['arguments']))
                        for c in message.get('tool_calls') or []] or None,
            usage=response.get('usage'), cost=0.0)

    llm_agent.generate = partial(local_generate, call_name='agent_response')
    user_simulator.generate = partial(local_generate, call_name='user_simulator_response')
    evaluator_nl_assertions.generate = partial(local_generate, call_name='nl_assertions_eval')
    llm_utils.generate = deny_external
    original_orchestrator = official_run.Orchestrator

    def instrumented_orchestrator(*args, **kwargs):
        orchestrator = original_orchestrator(*args, **kwargs)
        original_tool = orchestrator.environment.make_tool_call

        def counted_tool(tool_name, requestor='assistant', **kwargs):
            nonlocal active_role
            active_role = 'simulator_tool' if requestor == 'user' else 'agent_tool'
            active = simulator if requestor == 'user' else agent
            active.budget.before_tool()
            record = {'name': tool_name, 'arguments': kwargs, 'ok': False}
            active.tool_calls.append(record)
            try:
                value = original_tool(tool_name, requestor=requestor, **kwargs)
                record.update(ok=tool_result_ok(value), result=str(value))
                return value
            except Exception as exc:
                record['error'] = str(exc)
                raise
        orchestrator.environment.make_tool_call = counted_tool
        return orchestrator

    official_run.Orchestrator = instrumented_orchestrator
    result = {'score': None, 'success': False}
    try:
        simulation = official_run.run_task(domain=row['category'], task=Task(**row['private']),
            agent='llm_agent', user='user_simulator', llm_agent='gpt-oss:20b', llm_user='gpt-oss:20b',
            max_steps=100, max_errors=10, seed=request['profile']['seed'])
        official = simulation.model_dump(mode='json')
        for message in official.get('messages', []):
            message.pop('raw_data', None)
        reward = official['reward_info']['reward']
        result.update(score={'reward': reward}, success=reward == 1.0, official=official)
    except Exception as exc:
        result['error'] = str(exc)
        result['failure_role'] = active_role
        result['diagnostic'] = traceback.format_exc()
    finally:
        driver.close()
        official_run.Orchestrator = original_orchestrator
    result.update(calls=agent.calls, tools=agent.tool_calls, internal_tool_calls=agent.internal_tool_calls,
                  simulator_calls=simulator.calls, simulator_tool_calls=simulator.budget.tools,
                  judge_calls=judge.calls, judge_model='gpt-oss:20b', simulator_model='gpt-oss:20b')
    return result
