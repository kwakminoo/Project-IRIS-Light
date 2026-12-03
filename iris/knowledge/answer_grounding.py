"""Explicit search results and attachment-text extraction helpers."""
from dataclasses import dataclass

_MARKERS = ("[자료 본문]", "BEGIN ATTACHMENT TEXT")

def search_failure_reply(error: str, query: str) -> str:
    """검색이 안 된 사실. 사용자에게 보여줄 문장이 아니다."""
    from iris.runtime.routine_search import SearchOutcome, format_evidence

    return format_evidence(
        SearchOutcome(query=query or "", error=error or "알 수 없음")
    )


def search_timeout_reply(query: str) -> str:
    return search_failure_reply("검색 시간 초과", query)


@dataclass(frozen=True)
class TodaySearch:
    ok: bool
    evidence: str
    reply: str
    urls: list[str]


def today_search(query: str) -> TodaySearch:
    from iris.runtime.routine_search import format_evidence, run_search

    text = " ".join((query or "").split())[:180]
    engine = "google_news" if any(word in text for word in ("뉴스", "속보")) else "google"
    outcome = run_search(text, engine=engine)
    if not outcome.ok:
        return TodaySearch(False, "", search_failure_reply(outcome.error, outcome.query or text), [])
    urls = [hit.link for hit in outcome.hits if hit.link]
    return TodaySearch(True, format_evidence(outcome), "", urls)


def evidence_corpus(*, web: str = "", wiki: str = "", material: str = "", code: str = "") -> str:
    return "\n".join(part for part in (web, wiki, material, code) if (part or "").strip())


def material_from_history(history: list | None) -> str:
    last = ""
    for item in reversed(history or []):
        if not isinstance(item, dict) or item.get("role") != "user":
            continue
        last = "\n".join(
            str(item.get(key) or "") for key in ("model_content", "content") if item.get(key)
        )
        break
    chunks: list[str] = []
    for marker in _MARKERS:
        if marker in last:
            chunks.append(last.split(marker, 1)[1])
    return "\n".join(chunks)
