"""Command-line interface for bm25-sieve (9 subcommands)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .engine import (
    audit_curator_bundle,
    filter_stream_by_exemplars,
    resurface_doppelganger,
    scan_markdown_vault,
    search_prometheus_vault,
    verify_license_token,
)
from .rust_core import benchmark_backends


def _read_json_input(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _emit(data: Any, *, as_json: bool = True) -> None:
    if as_json:
        print(json.dumps(data, indent=2))
    else:
        for k, v in data.items():
            print(f"{k}: {v}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bm25-sieve",
        description="BM25 + char-trigram exemplar sieve, Markdown vault search, and doppelganger resurfacer.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_sv = sub.add_parser("sieve", help="Filter incoming stream items by golden exemplars")
    p_sv.add_argument("input_json", type=Path)
    p_sv.add_argument("--min-score", type=float, default=0.15)
    p_sv.add_argument("--json", action="store_true")

    p_sr = sub.add_parser("search", help="Search documents JSON with BM25 and snippet highlighting")
    p_sr.add_argument("input_json", type=Path)
    p_sr.add_argument("--query", default=None)
    p_sr.add_argument("--top-k", type=int, default=5)
    p_sr.add_argument("--json", action="store_true")

    p_rs = sub.add_parser("resurface", help="Resurface age-weighted archival notes")
    p_rs.add_argument("input_json", type=Path)
    p_rs.add_argument("--min-age-days", type=float, default=30.0)
    p_rs.add_argument("--top-k", type=int, default=3)
    p_rs.add_argument("--json", action="store_true")

    p_vlt = sub.add_parser("scan-vault", help="Scan a local Markdown directory and search it")
    p_vlt.add_argument("vault_dir", type=Path)
    p_vlt.add_argument("query", type=str)
    p_vlt.add_argument("--top-k", type=int, default=5)
    p_vlt.add_argument("--json", action="store_true")

    p_aud = sub.add_parser("audit", help="Run full sieve + search + doppelganger bundle audit")
    p_aud.add_argument("input_json", type=Path)
    p_aud.add_argument("--json", action="store_true")

    p_st = sub.add_parser("stats", help="Summarize Markdown vault file count and bytes")
    p_st.add_argument("vault_dir", type=Path, default=Path("."), nargs="?")
    p_st.add_argument("--json", action="store_true")

    p_lic = sub.add_parser("verify-license", help="Verify OSS MIT license status")
    p_lic.add_argument("--token", default=None)
    p_lic.add_argument("--json", action="store_true")

    p_bench = sub.add_parser("benchmark", help="Benchmark Python fallback vs Pure Safe Rust worker")
    p_bench.add_argument("--iterations", type=int, default=200)
    p_bench.add_argument("--json", action="store_true")

    sub.add_parser("mcp", help="Run stdio JSON-RPC 2.0 MCP server (2026-07-28)")

    args = parser.parse_args(argv)
    if args.command == "sieve":
        payload = _read_json_input(args.input_json)
        _emit(
            filter_stream_by_exemplars(
                payload.get("exemplars", []),
                payload.get("candidates", []),
                min_score=float(payload.get("min_score", args.min_score)),
            ),
            as_json=True,
        )
        return 0
    if args.command == "search":
        payload = _read_json_input(args.input_json)
        q = str(args.query if args.query is not None else payload.get("query", ""))
        _emit(
            search_prometheus_vault(
                payload.get("documents", []),
                q,
                top_k=int(payload.get("top_k", args.top_k)),
            ),
            as_json=True,
        )
        return 0
    if args.command == "resurface":
        payload = _read_json_input(args.input_json)
        _emit(
            resurface_doppelganger(
                payload.get("notes", []),
                str(payload.get("context_text", "")),
                min_age_days=float(payload.get("min_age_days", args.min_age_days)),
                top_k=int(payload.get("top_k", args.top_k)),
            ),
            as_json=True,
        )
        return 0
    if args.command == "scan-vault":
        _emit(scan_markdown_vault(args.vault_dir, args.query, top_k=args.top_k), as_json=True)
        return 0
    if args.command == "audit":
        payload = _read_json_input(args.input_json)
        _emit(audit_curator_bundle(payload), as_json=True)
        return 0
    if args.command == "stats":
        files = list(args.vault_dir.rglob("*.md")) if args.vault_dir.is_dir() else []
        total_bytes = sum(p.stat().st_size for p in files if p.is_file())
        _emit(
            {
                "vault_dir": str(args.vault_dir),
                "markdown_files": len(files),
                "total_bytes": total_bytes,
            },
            as_json=True,
        )
        return 0
    if args.command == "verify-license":
        _emit(verify_license_token(args.token), as_json=True)
        return 0
    if args.command == "benchmark":
        _emit(benchmark_backends(args.iterations), as_json=True)
        return 0
    if args.command == "mcp":
        from .mcp_server import run_stdio_server

        run_stdio_server()
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
