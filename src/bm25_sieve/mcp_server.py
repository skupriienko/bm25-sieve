"""Zero-dependency Stdio JSON-RPC 2.0 MCP Server (protocolVersion 2026-07-28) for bm25-sieve."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, TextIO

from .engine import (
    audit_curator_bundle,
    filter_stream_by_exemplars,
    resurface_doppelganger,
    scan_markdown_vault,
    search_prometheus_vault,
    verify_license_token,
)
from .rust_core import benchmark_backends

SERVER_NAME = "bm25-sieve-mcp"
SERVER_VERSION = "1.0.2"
PROTOCOL_VERSION = "2026-07-28"
MAX_STDIN_LINE_BYTES = 4_194_304

TOOLS: list[dict[str, Any]] = [
    {
        "name": "curator_filter_stream",
        "description": "Filter incoming stream items by golden exemplars using BM25 + char-trigram cosine.",
        "inputSchema": {
            "type": "object",
            "required": ["exemplars", "candidates"],
            "properties": {
                "exemplars": {"type": "array"},
                "candidates": {"type": "array"},
                "min_score": {"type": "number"},
            },
        },
    },
    {
        "name": "curator_search_vault",
        "description": "Search documents with BM25 and snippet highlighting.",
        "inputSchema": {
            "type": "object",
            "required": ["documents", "query"],
            "properties": {
                "documents": {"type": "array"},
                "query": {"type": "string"},
                "top_k": {"type": "integer"},
            },
        },
    },
    {
        "name": "curator_resurface_doppelganger",
        "description": "Resurface age-weighted archival notes relevant to current context.",
        "inputSchema": {
            "type": "object",
            "required": ["notes", "context_text"],
            "properties": {
                "notes": {"type": "array"},
                "context_text": {"type": "string"},
                "min_age_days": {"type": "number"},
                "top_k": {"type": "integer"},
            },
        },
    },
    {
        "name": "curator_scan_markdown_vault",
        "description": "Scan a local Markdown directory and search it with BM25.",
        "inputSchema": {
            "type": "object",
            "required": ["vault_dir", "query"],
            "properties": {
                "vault_dir": {"type": "string"},
                "query": {"type": "string"},
                "top_k": {"type": "integer"},
            },
        },
    },
    {
        "name": "curator_audit_bundle",
        "description": "Run sieve, vault search, and doppelganger resurfacer over a bundle.",
        "inputSchema": {
            "type": "object",
            "required": ["bundle"],
            "properties": {"bundle": {"type": "object"}},
        },
    },
    {
        "name": "curator_vault_stats",
        "description": "Count Markdown files and total bytes in a local directory.",
        "inputSchema": {"type": "object", "properties": {"vault_dir": {"type": "string"}}},
    },
    {
        "name": "curator_verify_license",
        "description": "Verify OSS MIT license status.",
        "inputSchema": {"type": "object", "properties": {"token": {"type": "string"}}},
    },
    {
        "name": "curator_benchmark",
        "description": "Benchmark Python fallback vs Pure Safe Rust worker.",
        "inputSchema": {"type": "object", "properties": {"iterations": {"type": "integer"}}},
    },
]


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "curator_filter_stream":
        return filter_stream_by_exemplars(
            args["exemplars"],
            args["candidates"],
            min_score=float(args.get("min_score", 0.15)),
        )
    if name == "curator_search_vault":
        return search_prometheus_vault(
            args["documents"],
            str(args["query"]),
            top_k=int(args.get("top_k", 5)),
        )
    if name == "curator_resurface_doppelganger":
        return resurface_doppelganger(
            args["notes"],
            str(args["context_text"]),
            min_age_days=float(args.get("min_age_days", 30.0)),
            top_k=int(args.get("top_k", 3)),
        )
    if name == "curator_scan_markdown_vault":
        return scan_markdown_vault(
            Path(str(args["vault_dir"])),
            str(args["query"]),
            top_k=int(args.get("top_k", 5)),
        )
    if name == "curator_audit_bundle":
        return audit_curator_bundle(args["bundle"])
    if name == "curator_vault_stats":
        vdir = Path(str(args.get("vault_dir", ".")))
        files = list(vdir.rglob("*.md")) if vdir.is_dir() else []
        total_bytes = sum(p.stat().st_size for p in files if p.is_file())
        return {"vault_dir": str(vdir), "markdown_files": len(files), "total_bytes": total_bytes}
    if name == "curator_verify_license":
        return verify_license_token(args.get("token"))
    if name == "curator_benchmark":
        return benchmark_backends(int(args.get("iterations", 200)))
    raise KeyError(f"Unknown tool {name!r}")


def handle_rpc_request(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method")
    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = req.get("params") or {}
        try:
            payload = _call_tool(str(params.get("name", "")), dict(params.get("arguments") or {}))
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload)}],
                    "isError": False,
                },
            }
        except (KeyError, TypeError, ValueError, OSError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                    "isError": True,
                },
            }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def run_stdio_server(stdin: TextIO | None = None, stdout: TextIO | None = None) -> None:
    in_stream = stdin or sys.stdin
    out_stream = stdout or sys.stdout
    for line in in_stream:
        if len(line.encode("utf-8")) > MAX_STDIN_LINE_BYTES:
            resp: dict[str, Any] | None = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Request line exceeds 4 MiB guard"},
            }
        else:
            raw = line.strip()
            if not raw:
                continue
            try:
                req = json.loads(raw)
                resp = handle_rpc_request(req)
            except json.JSONDecodeError as exc:
                resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": str(exc)},
                }
        if resp is not None:
            out_stream.write(json.dumps(resp) + "\n")
            out_stream.flush()


def main() -> None:
    run_stdio_server()


if __name__ == "__main__":
    main()
