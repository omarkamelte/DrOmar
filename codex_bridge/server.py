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


def error(code, message):
    return {"error": {"code": code, "message": message}}


def call_tool(params):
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
            "serverInfo": {"name": "dromar-codex-smoke", "version": "0.1.0"}
        }}
    if method == "ping":
        return {"result": {}}
    if method == "tools/list":
        return {"result": {"tools": [TOOL]}}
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
