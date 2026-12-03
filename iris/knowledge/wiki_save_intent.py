"""Technical source URL/path extraction; no task intent or implicit execution."""
import re
from pathlib import Path
from urllib.parse import urlparse

_URL_RE = re.compile(r"https?://[^\s<>\"')\]]+", re.IGNORECASE)
_QUOTED_PATH_RE = re.compile(
    r'["\']([^"\']+\.(?:pdf|md|markdown|txt|csv|json|html?))["\']',
    re.IGNORECASE,
)
_WIN_PATH_RE = re.compile(
    r"(?:[A-Za-z]:\\|\\\\)[^\s<>\"']+\.(?:pdf|md|markdown|txt|csv|json|html?)",
    re.IGNORECASE,
)
_POSIX_PATH_RE = re.compile(
    r"(?:~/?|/)[^\s<>\"']+\.(?:pdf|md|markdown|txt|csv|json|html?)",
    re.IGNORECASE,
)

def _is_url(s: str) -> bool:
    try:
        p = urlparse(s.strip())
    except ValueError:
        return False
    return p.scheme in ("http", "https") and bool(p.netloc)

def _valid_file(path: str) -> bool:
    p = Path(path.strip().strip('"').strip("'")).expanduser()
    return p.is_file()

def extract_source_candidates(
    text: str,
    attachments: list[str] | tuple[str, ...] = (),
) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()

    def add(s: str) -> None:
        key = s.strip()
        if not key or key in seen:
            return
        seen.add(key)
        out.append(key)

    for raw in attachments:
        p = str(raw).strip()
        if p and _valid_file(p):
            add(str(Path(p).expanduser().resolve()))

    for m in _URL_RE.finditer(text or ""):
        add(m.group(0).rstrip(".,;:)"))

    for m in _QUOTED_PATH_RE.finditer(text or ""):
        p = m.group(1)
        if _valid_file(p):
            add(str(Path(p).expanduser().resolve()))

    for pat in (_WIN_PATH_RE, _POSIX_PATH_RE):
        for m in pat.finditer(text or ""):
            p = m.group(0).rstrip(".,;:)")
            if _valid_file(p):
                add(str(Path(p).expanduser().resolve()))

    return out
