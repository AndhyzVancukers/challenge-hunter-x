"""MCP server minimal CHALLENGE HUNTER X (JSON-RPC 2.0 lewat stdio).

Ini implementasi minimal subset MCP, stdlib saja: hanya initialize,
notifications/initialized, ping, tools/list, dan tools/call. Bukan
implementasi MCP penuh (tidak ada resources, prompts, sampling, atau
transport HTTP/SSE). Cukup untuk client MCP yang memanggil tools.

Tools: solve_challenge, backends, history.
"""
import json
import sys

from .api import result_to_dict
from .coordinator import solve
from .solvers import screenshot
from .solvers.math_solver import optional_backends
from .store import Store

PROTOCOL_VERSION = "2024-11-05"

TOOLS = [
    {
        "name": "solve_challenge",
        "description": "Selesaikan tantangan kode rahasia/kripto/CTF dari teks; "
                       "mengembalikan kategori dan solusi terverifikasi/kandidat.",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
    },
    {
        "name": "backends",
        "description": "Status backend opsional (sympy, z3, OCR).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "history",
        "description": "Riwayat solusi tersimpan di SQLite.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 10}},
        },
    },
]


def _tool_call(name, args, store):
    if name == "solve_challenge":
        text = args.get("text", "")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("argumen text wajib string tidak kosong")
        return result_to_dict(solve(text, store=store))
    if name == "backends":
        return {**optional_backends(), "ocr": screenshot.ocr_backend()}
    if name == "history":
        limit = int(args.get("limit", 10))
        rows = store.history(limit=max(1, min(limit, 100))) if store else []
        return {"history": [
            {"category": r[0], "method": r[1], "answer": r[2],
             "verified": bool(r[3])} for r in rows]}
    raise ValueError(f"tool tidak dikenal: {name}")


def handle(request, store=None):
    """Tangani satu request JSON-RPC (dict). None untuk notifikasi."""
    method = request.get("method", "")
    req_id = request.get("id")
    params = request.get("params") or {}

    def ok(result):
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    def err(code, message):
        return {"jsonrpc": "2.0", "id": req_id,
                "error": {"code": code, "message": message}}

    if method == "initialize":
        return ok({
            "protocolVersion": params.get("protocolVersion", PROTOCOL_VERSION),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "challenge-hunter-x", "version": "3.0.0"},
        })
    if method.startswith("notifications/"):
        return None
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name", "")
        args = params.get("arguments") or {}
        try:
            payload = _tool_call(name, args, store)
        except Exception as exc:  # laporkan sebagai tool error, bukan crash
            return ok({"content": [{"type": "text", "text": str(exc)}],
                       "isError": True})
        return ok({"content": [{"type": "text",
                                 "text": json.dumps(payload)}],
                   "isError": False})
    if req_id is None:
        return None
    return err(-32601, f"method tidak dikenal: {method}")


def serve_stdio(db="challenge_hunter_x.db", stdin=None, stdout=None):
    # Store dimiliki fungsi ini; ditutup di finally saat stdin habis,
    # KeyboardInterrupt, atau exception apa pun.
    store = Store(db) if db else None
    try:
        _serve_loop(store, stdin or sys.stdin, stdout or sys.stdout)
    finally:
        if store is not None:
            store.close()


def _serve_loop(store, stdin, stdout):
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except ValueError:
            response = {"jsonrpc": "2.0", "id": None,
                        "error": {"code": -32700, "message": "parse error"}}
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()
            continue
        response = handle(request, store=store)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()
