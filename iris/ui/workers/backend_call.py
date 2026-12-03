"""백엔드 한 번 호출해서 답만 걷어오기 — 워커들이 공유한다.

인수인계문 요약도, 루틴 실행도 결국 "이 모델에 이 messages 를 보내고 텍스트를
받아라"는 같은 일이다. 다른 점은 무엇을 물어보고 결과를 어디에 쓰느냐뿐이라
호출 자체는 여기 한 군데 둔다.

어느 백엔드로 갈지는 **UI 스레드가 정해서** `BackendRoute` 에 담아 넘긴다.
해석에 DB(등록된 API 설정)가 필요하기 때문에 워커가 직접 고르면 안 된다.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

BACKEND_OLLAMA = "ollama"
BACKEND_AGENT = "agent"
BACKEND_API = "api"

DEFAULT_TIMEOUT_SEC = 90.0


@dataclass
class BackendRoute:
    """어디로 보낼지. 비밀값이 들어오므로 로그에 통째로 찍지 않는다."""

    backend: str
    model: str
    base_url: str = ""
    api_key: str = ""
    auth_style: str = "bearer"
    command: str = "iris-agent"
    # resolve_iris_agent_inference() 결과
    target: Any = None
    extra: dict[str, str] = field(default_factory=dict)


def collect_reply(
    route: BackendRoute,
    messages: list[dict[str, str]],
    *,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
    cancelled: Callable[[], bool] | None = None,
    think: bool = False,
    request_observer=None,
) -> str:
    """스트림을 끝까지 받아 본문만 이어 붙인다."""
    stop = cancelled or (lambda: False)
    backend = (route.backend or "").strip().lower()
    if backend == BACKEND_AGENT:
        target = route.target
        if target is None or target.provider != "custom" or not target.base_url.strip():
            raise RuntimeError("The selected model provider is not configured.")
        from iris.infrastructure.runtime_profile import profile_for
        local_profile = profile_for(target.model, target.base_url)
        route = BackendRoute(
            backend=BACKEND_OLLAMA if local_profile else BACKEND_API,
            model=target.model,
            base_url=target.base_url,
            api_key=target.api_key,
            auth_style=route.auth_style,
        )
        backend = route.backend
        if local_profile:
            think = local_profile.reasoning_effort
    if backend == BACKEND_API:
        return _api(route, messages, timeout_sec, stop, request_observer)
    return _ollama(route, messages, timeout_sec, stop, think, request_observer)


def _ollama(route, messages, timeout_sec, stop, think, request_observer=None) -> str:
    from iris.infrastructure.ollama_client import OllamaClient

    client = OllamaClient(
        route.base_url or "http://127.0.0.1:11434/v1", timeout_sec=timeout_sec
    )
    parts: list[str] = []
    options = {"request_observer": request_observer} if request_observer else {}
    for ev in client.stream_chat(route.model, messages, think=think, **options):
        if stop():
            break
        _record_usage(request_observer, ev)
        chunk = ev.get("content")
        if isinstance(chunk, str) and chunk:
            parts.append(chunk)
        if ev.get("done"):
            break
    return "".join(parts)


def _api(route, messages, timeout_sec, stop, request_observer=None) -> str:
    from iris.infrastructure.openai_compat_client import stream_chat

    parts: list[str] = []
    options = {"request_observer": request_observer} if request_observer else {}
    for ev in stream_chat(
        route.base_url,
        route.api_key,
        route.model,
        messages,
        auth_style=route.auth_style,
        timeout=timeout_sec,
        **options,
    ):
        if stop():
            break
        _record_usage(request_observer, ev)
        chunk = ev.get("content")
        if isinstance(chunk, str) and chunk:
            parts.append(chunk)
        if ev.get("done"):
            break
    return "".join(parts)


def _record_usage(observer, event):
    if observer is None or not (event.get("usage") is not None or event.get("done")):
        return
    try:
        if not getattr(observer, "enabled", lambda: True)():
            return
        raw = event.get("raw") or {}
        usage = raw.get("usage") or {}
        incoming = usage.get("prompt_tokens", usage.get("input_tokens", raw.get("prompt_eval_count")))
        outgoing = usage.get("completion_tokens", usage.get("output_tokens", raw.get("eval_count")))
        observer("model_usage", {"input_tokens": incoming if type(incoming) is int and incoming >= 0 else None,
                                 "output_tokens": outgoing if type(outgoing) is int and outgoing >= 0 else None,
                                 "request_id": None})
    except Exception:
        pass  # Recording must not interrupt consumption of the response stream.


if __name__ == "__main__":
    r = BackendRoute(backend="ollama", model="m")
    assert r.base_url == "" and r.target is None and r.extra == {}
    assert r.command == "iris-agent"
    assert BackendRoute(backend="api", model="m", auth_style="x-api-key").auth_style == "x-api-key"

    print("backend_call self-check ok")
