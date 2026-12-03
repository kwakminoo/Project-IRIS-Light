"""Keep background embedding out of an active Ollama agent turn, including tools."""
from collections import Counter
from contextlib import contextmanager
from threading import Condition
from urllib.parse import urlsplit

_condition = Condition()
_generation: Counter = Counter()
_embedding: set[str] = set()


def _server(url: str) -> str:
    parsed = urlsplit(url)
    host = parsed.hostname or "localhost"
    if host in {"localhost", "127.0.0.1", "::1"}:
        host = "loopback"
    return f"{parsed.scheme}://{host}:{parsed.port or 80}"


@contextmanager
def generation_slot(url: str, cancelled=lambda: False, *, related_urls=()):
    # ponytail: process-local coordination; independent apps still need separate Ollama endpoints.
    keys = {_server(value) for value in (url, *related_urls)}
    with _condition:
        _generation.update(keys)
    try:
        with _condition:
            while any(key in _embedding for key in keys) and not cancelled():
                _condition.wait(0.1)
        yield not cancelled()
    finally:
        with _condition:
            for key in keys:
                _generation[key] -= 1
                if not _generation[key]:
                    del _generation[key]
            _condition.notify_all()


@contextmanager
def embedding_slot(url: str):
    key = _server(url)
    with _condition:
        acquired = not _generation[key] and key not in _embedding
        if acquired:
            _embedding.add(key)
    try:
        yield acquired
    finally:
        if acquired:
            with _condition:
                _embedding.remove(key)
                _condition.notify_all()
