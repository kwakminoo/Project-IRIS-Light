"""Technical code extraction for the explicitly invoked image-code tool."""
from __future__ import annotations
import base64
import re
from pathlib import Path
from iris.system.project_ops import extract_first_code_block

_CODE_ONLY_PROMPT = "코드만 출력. 설명·파일명·완료 문장 금지"
_CODE_HINT = re.compile(
    r"(^\s*(import|from|def|class|for|while|if|return|print|const|let|var|function)\b)|[{}=();]",
    re.M,
)
_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
}

def extracted_code(text: str) -> str:
    block = extract_first_code_block(text or "")
    if block and str(block.get("code") or "").strip():
        return str(block["code"])
    raw = (text or "").strip()
    if not raw:
        return ""
    if _CODE_HINT.search(raw):
        return raw
    return ""

def extract_image_code(
    image_path: str,
    *,
    model: str,
    ollama_base_url: str = "",
    api_base_url: str = "",
    api_key: str = "",
    auth_style: str = "bearer",
) -> str:
    """코드만 한 번. Hermes 스트림·tool_choice·options 는 쓰지 않는다."""
    path = Path(image_path)
    try:
        data = path.read_bytes()
    except OSError:
        return ""
    if not data or not model:
        return ""
    if not api_base_url:
        from iris.infrastructure.ollama_client import OllamaClient

        return OllamaClient(ollama_base_url).chat_once_with_images(
            model, _CODE_ONLY_PROMPT, [data]
        )
    from iris.infrastructure.openai_compat_client import _http_json, normalize_base_url

    root = normalize_base_url(api_base_url)
    if not root:
        return ""
    mime = _MIME.get(path.suffix.lower(), "image/png")
    data_url = f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"
    body = {
        "model": model,
        "stream": False,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": _CODE_ONLY_PROMPT},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            }
        ],
    }
    obj = _http_json(
        "POST",
        f"{root}/chat/completions",
        api_key=api_key,
        auth_style=auth_style,
        body=body,
        timeout=90.0,
    )
    choices = obj.get("choices") if isinstance(obj, dict) else None
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return ""
    message = choices[0].get("message") if isinstance(choices[0].get("message"), dict) else {}
    content = message.get("content") if isinstance(message, dict) else ""
    if isinstance(content, list):
        parts = [
            str(part.get("text") or "")
            for part in content
            if isinstance(part, dict) and part.get("type") == "text"
        ]
        return "".join(parts)
    return str(content or "")
