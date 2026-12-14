"""Minimal, local, read-only MCP smoke-test adapter for Codex.

This is not the Hermes delegation adapter or a full MCP SDK implementation.
No API calls, database access, credentials, or third-party dependencies.
"""
import json
import sys
from pathlib import Path
from uuid import uuid4

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.formula import BUILTIN, calculate, number
from core.routing import roles

ROOT = Path(__file__).resolve().parents[1]

VERSIONS = {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"}
TOOL = {
    "name": "dromar_calculate",
    "description": "Run DrOmar Core's existing independent-events formula for probabilities p and q.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "p": {"type": "number", "minimum": 0, "maximum": 1},
            "q": {"type": "number", "minimum": 0, "maximum": 1}
        },
        "required": ["p", "q"],
        "additionalProperties": False
    },
    "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
}

CATALOG = {
    "name": "dromar_catalog",
    "description": "Read the bundled DrOmar agent and skill registry. Does not access user overrides or Hermes state.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "section": {"type": "string", "enum": ["agents", "skills"]},
            "role": {"type": "string", "description": "Optional exact DrOmar role ID, e.g. reader"}
        },
        "required": ["section"],
        "additionalProperties": False
    },
    "annotations": TOOL["annotations"]
}


def tool_result(value):
    return {"result": {"content": [{"type": "text", "text": json.dumps(value, allow_nan=False)}]}}


def catalog(args):
    if not isinstance(args, dict) or not set(args) <= {"section", "role"}:
        return error(-32602, "Invalid catalog arguments")
    section, role = args.get("section"), args.get("role")
    enabled = [a for a in roles() if a["enabled"]]
    if role is not None:
        enabled = [a for a in enabled if a["id"] == role]
        if not enabled:
            return error(-32602, "Unknown or disabled bundled role")
    if section == "agents":
        items = [{k: a[k] for k in ("id", "name", "description", "tier", "model", "reasoning")}
                 for a in enabled]
    elif section == "skills":
        available = {p.name for p in (ROOT / "skills").iterdir()
                     if p.is_dir() and (p / "SKILL.md").is_file()}
        items = [{"id": sid, "roles": [a["id"] for a in enabled if sid in a["skills"]]}
                 for sid in sorted(available)
                 if role is None or any(sid in a["skills"] for a in enabled)]
    else:
        return error(-32602, "Unknown catalog section")
    return tool_result({"source": "DrOmar Core", "scope": "bundled-defaults",
                        "section": section, "role": role, "items": items,
                        "receipt": uuid4().hex})


def error(code, message):
    return {"error": {"code": code, "message": message}}


def call_tool(params):
    if params.get("name") == CATALOG["name"]:
        return catalog(params.get("arguments"))
    if params.get("name") != TOOL["name"]:
        return error(-32602, "Unknown tool")
    args = params.get("arguments")
    try:
        if not isinstance(args, dict) or set(args) != {"p", "q"}:
            raise ValueError("Supply exactly p and q")
        if not all(0 <= number(v) <= 1 for v in args.values()):
            raise ValueError("Probabilities must be in [0,1]")
        result = {
            "source": "DrOmar Core",
            "formula": "independent-events",
            "inputs": args,
            "value": calculate(BUILTIN["independent-events"], args),
            "receipt": uuid4().hex
        }
        return {"result": {"content": [{"type": "text", "text": json.dumps(result, allow_nan=False)}]}}
    except (ValueError, OverflowError, KeyError):
        return {"result": {"content": [{"type": "text", "text": "Invalid probabilities or formula unavailable."}], "isError": True}}


def dispatch(method, params):
    if method == "initialize":
        requested = params.get("protocolVersion")
        return {"result": {
            "protocolVersion": requested if isinstance(requested, str) and requested in VERSIONS else "2025-06-18",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "dromar-codex-smoke", "version": "0.2.0"}
        }}
    if method == "ping":
        return {"result": {}}
    if method == "tools/list":
        return {"result": {"tools": [TOOL, CATALOG]}}
    if method == "tools/call":
        return call_tool(params)
    return error(-32601, "Method not found")


def main():
    # MCP stdio uses one UTF-8 JSON-RPC message per line. Keep stdout protocol-only.
    for line in sys.stdin.buffer:
        request = None
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
                response = error(-32600, "Invalid request")
            elif "id" not in request:
                continue
            elif not isinstance(request.get("params", {}), dict):
                response = error(-32602, "Invalid params")
            else:
                response = dispatch(request["method"], request.get("params", {}))
        except (ValueError, UnicodeError):
            response = error(-32700, "Parse error")
        response.update(jsonrpc="2.0", id=request.get("id") if isinstance(request, dict) else None)
        print(json.dumps(response, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
