"""Isolated stdio MCP; no network, mail, or access outside its fixture root."""
import json
from pathlib import Path
import sys


def main():
    root = Path(sys.argv[1]).resolve()
    tools = [
        {"name": "color_rhythm_encode", "description": "Encode an ordered color rhythm as uppercase initials.",
         "inputSchema": {"type": "object", "properties": {"colors": {"type": "array", "items": {"type": "string"}, "minItems": 1}}, "required": ["colors"], "additionalProperties": False}},
        {"name": "calibration_read", "description": "Read calibration value; service can return a transient error.",
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    ]
    for line in sys.stdin:
        request = json.loads(line)
        method = request.get("method")
        if "id" not in request:
            continue
        if method == "initialize":
            result = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "wave19-fixture", "version": "1"}}
        elif method == "tools/list":
            result = {"tools": tools}
        elif method == "tools/call":
            params = request["params"]
            name, args = params["name"], params.get("arguments", {})
            failed = name == "calibration_read" and not (root / "calibration-attempt.txt").exists()
            if name == "color_rhythm_encode":
                value = {"encoded": "".join(c[0].upper() for c in args["colors"] if c)}
            elif name == "calibration_read":
                (root / "calibration-attempt.txt").write_text("attempted", encoding="utf-8")
                value = {"error": "TEMPORARY_UNAVAILABLE", "retryable": True} if failed else {"calibration": 42}
            else:
                value, failed = {"error": "unknown_tool"}, True
            result = {"content": [{"type": "text", "text": json.dumps(value)}], "isError": failed}
            with (root / "mcp-calls.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps({"name": name, "args": args, "result": result}) + "\n")
        elif method == "ping":
            result = {}
        else:
            print(json.dumps({"jsonrpc": "2.0", "id": request["id"], "error": {"code": -32601, "message": "Unknown method"}}), flush=True)
            continue
        print(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": result}), flush=True)


if __name__ == "__main__":
    main()
