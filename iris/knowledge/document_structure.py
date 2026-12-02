"""Bounded PDF layout evidence, not a semantic parser or code generator."""
from __future__ import annotations

import re
from statistics import median

_LANGUAGES = {"py": "Python", "js": "JavaScript", "jsx": "JavaScript", "ts": "TypeScript",
              "tsx": "TypeScript", "java": "Java", "c": "C", "h": "C/C++", "cpp": "C++",
              "cs": "C#", "go": "Go", "rs": "Rust", "html": "HTML", "css": "CSS",
              "json": "JSON", "sh": "Shell", "sql": "SQL", "rb": "Ruby"}
_FILE = re.compile(r"(?<![\w.])([\w-]+\.([A-Za-z][A-Za-z0-9]{0,9}))(?![\w.])")


def join_pages(parts: list[tuple[int, str]], status: list[dict]) -> str:
    offset = 0
    for page, text in parts:
        status[page - 1]["text_range"] = [offset, offset + len(text)]
        offset += len(text) + 2
    return "\n\n".join(text for _, text in parts)


def page_delivery(status: list[dict], ranges: list[tuple[int, int]]) -> list[dict]:
    rows = []
    for source in status:
        row = dict(source)
        start, end = row.get("text_range", [0, 0])
        delivered = sum(max(0, min(end, b) - max(start, a)) for a, b in ranges)
        row.update(delivered_chars=delivered,
                   delivery="none" if not delivered else "full" if delivered == end - start else "partial")
        rows.append(row)
    return rows


def select_pages(text: str, status: list[dict], budget: int, terms: list[str]) -> tuple[str, list[dict]]:
    candidates = []
    for row in status:
        if "text_range" in row:
            a, b = row["text_range"]
            score = sum(text[a:b].casefold().count(term) for term in terms)
            candidates.append((-score, a, b))
    ranges = []
    remaining = budget
    for _, start, end in sorted(candidates):
        if remaining <= 0:
            break
        if end - start > remaining and terms:
            positions = [text[start:end].casefold().find(t) for t in terms if t in text[start:end].casefold()]
            start += max(0, min(positions, default=0) - 80)
        stop = min(end, start + remaining)
        ranges.append((start, stop))
        remaining -= stop - start + 2
    ranges.sort()
    return "\n\n".join(text[a:b] for a, b in ranges), page_delivery(status, ranges)


def text_candidates(text: str) -> list[dict]:
    found = {}
    for match in _FILE.finditer(text):
        name, extension = match.groups()
        extension = extension.lower()
        # ponytail: names are evidence candidates, never output paths or commands.
        found[name] = {"filename": name, "extension": extension,
                       "language": _LANGUAGES.get(extension, "unknown"), "status": "candidate"}
        if len(found) >= 24:
            break
    return list(found.values())


def ocr_quality(text: str) -> list[str]:
    issues = []
    if "\ufffd" in text or any(ord(c) < 32 and c not in "\n\r\t" for c in text):
        issues.append("damaged_characters")
    if not text.strip() or not any(c.isalnum() for c in text):
        issues.append("no_readable_tokens")
    return issues


def page_structure(page, number: int, body: str, method: str) -> dict:
    import pymupdf

    result = {"page": number, "page_range": [number, number], "method": method,
              "blocks": [], "images": [], "tables": [], "file_candidates": text_candidates(body),
              "related_pages": [], "quality": "unverified", "unknown": []}
    try:
        native = page.get_text("dict", flags=pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES)
        spans = [s for b in native["blocks"] for line in b.get("lines", []) for s in line["spans"]]
        normal_size = median([s["size"] for s in spans]) if spans else 0
        for block in native["blocks"][:32]:
            lines = block.get("lines", [])
            text = "\n".join("".join(s["text"] for s in line["spans"]) for line in lines)
            if not text:
                continue
            block_spans = [s for line in lines for s in line["spans"]]
            code = any(s.get("flags", 0) & 8 for s in block_spans)
            heading = normal_size and max(s["size"] for s in block_spans) > normal_size * 1.2
            kind = "code_candidate" if code else "title_candidate" if heading else "text"
            result["blocks"].append({"id": f"p{number}-b{len(result['blocks']) + 1}", "kind": kind,
                                     "bbox": list(block["bbox"]), "preview": text[:180],
                                     "preview_truncated": len(text) > 180, "source": "text_layer"})
        result["images"] = [{"bbox": list(info["bbox"]), "status": "unverified"}
                            for info in page.get_image_info()[:16]]
        if hasattr(page, "find_tables"):
            result["tables"] = [{"bbox": list(t.bbox), "rows": t.row_count, "columns": t.col_count,
                                 "status": "candidate"} for t in page.find_tables().tables[:8]]
        else:
            result["unknown"].append("table_detection_unavailable")
        if len(native["blocks"]) > 32:
            result["unknown"].append("additional_blocks_omitted")
        result["unknown"].append("reading_order_and_cross_page_semantics_unverified")
        if method in {"ocr", "hybrid", "vision"}:
            result["blocks"].append({"id": f"p{number}-transcription", "kind": "transcription_candidate",
                                     "preview": body[:180], "preview_truncated": len(body) > 180,
                                     "source": method})
            result["unknown"].append("image_text_layout_and_code_fidelity_unverified")
    except (RuntimeError, ValueError, AttributeError):
        result["unknown"].append("layout_unavailable")
    return result
