"""Integration tests for CLI (9 commands), MCP server (8 tools), and Rust worker."""

from __future__ import annotations

import json
from pathlib import Path

from bm25_sieve import cli, using_rust_backend
from bm25_sieve.mcp_server import PROTOCOL_VERSION, TOOLS, handle_rpc_request


def test_rust_worker_binary_is_available() -> None:
    assert using_rust_backend() is True


def test_cli_all_commands(tmp_path: Path) -> None:
    s_file = tmp_path / "sieve.json"
    s_file.write_text(
        json.dumps({"exemplars": ["Rust"], "candidates": ["Rust guide"]}),
        encoding="utf-8",
    )
    assert cli.main(["sieve", str(s_file), "--json"]) == 0

    sr_file = tmp_path / "search.json"
    sr_file.write_text(
        json.dumps({"documents": [{"doc_id": "d1", "content": "Rust guide"}], "query": "Rust"}),
        encoding="utf-8",
    )
    assert cli.main(["search", str(sr_file), "--json"]) == 0

    rs_file = tmp_path / "resurface.json"
    rs_file.write_text(
        json.dumps(
            {
                "notes": [{"note_id": "n1", "content": "Rust guide", "age_days": 60.0}],
                "context_text": "Rust",
            }
        ),
        encoding="utf-8",
    )
    assert cli.main(["resurface", str(rs_file), "--json"]) == 0

    (tmp_path / "vault.md").write_text("Rust guide", encoding="utf-8")
    assert cli.main(["scan-vault", str(tmp_path), "Rust", "--json"]) == 0
    assert cli.main(["stats", str(tmp_path), "--json"]) == 0

    aud_file = tmp_path / "audit.json"
    aud_file.write_text(
        json.dumps(
            {
                "exemplars": ["Rust"],
                "candidates": ["Rust"],
                "documents": [],
                "query": "Rust",
                "notes": [],
            }
        ),
        encoding="utf-8",
    )
    assert cli.main(["audit", str(aud_file), "--json"]) == 0
    assert cli.main(["verify-license", "--json"]) == 0
    assert cli.main(["benchmark", "--iterations", "5", "--json"]) == 0


def test_mcp_initialize_and_eight_tools(tmp_path: Path) -> None:
    init_resp = handle_rpc_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init_resp is not None
    assert init_resp["result"]["protocolVersion"] == PROTOCOL_VERSION

    list_resp = handle_rpc_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert list_resp is not None
    assert len(list_resp["result"]["tools"]) == 8
    assert len(TOOLS) == 8

    calls = [
        ("curator_filter_stream", {"exemplars": ["Rust"], "candidates": ["Rust"]}),
        ("curator_search_vault", {"documents": [], "query": "Rust"}),
        ("curator_resurface_doppelganger", {"notes": [], "context_text": "Rust"}),
        ("curator_scan_markdown_vault", {"vault_dir": str(tmp_path), "query": "Rust"}),
        (
            "curator_audit_bundle",
            {"bundle": {"exemplars": [], "candidates": [], "documents": [], "notes": []}},
        ),
        ("curator_vault_stats", {"vault_dir": str(tmp_path)}),
        ("curator_verify_license", {}),
        ("curator_benchmark", {"iterations": 5}),
    ]
    for idx, (tool_name, args) in enumerate(calls, start=10):
        resp = handle_rpc_request(
            {
                "jsonrpc": "2.0",
                "id": idx,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": args},
            }
        )
        assert resp is not None
        assert resp["result"]["isError"] is False
