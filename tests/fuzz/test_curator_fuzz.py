"""Fuzz and adversarial input resilience tests."""
from __future__ import annotations

import io
import json

from curator_bm25_sieve.mcp_server import MAX_STDIN_LINE_BYTES, run_stdio_server
from curator_bm25_sieve.rust_core.fallback import (
    filter_stream_by_exemplars,
    resurface_doppelganger,
    search_prometheus_vault,
)


def test_fuzz_empty_inputs() -> None:
    assert filter_stream_by_exemplars([], [])["status"] == "empty"
    assert search_prometheus_vault([], "")["hit_count"] == 0
    assert resurface_doppelganger([], "")["resurfaced_count"] == 0


def test_mcp_4mib_guard_and_malformed_json() -> None:
    oversized = "x" * (MAX_STDIN_LINE_BYTES + 16) + "\n"
    bad_json = "{not-valid-json\n"
    stdin = io.StringIO(oversized + bad_json)
    stdout = io.StringIO()
    run_stdio_server(stdin=stdin, stdout=stdout)
    lines = [json.loads(line) for line in stdout.getvalue().splitlines() if line.strip()]
    assert len(lines) == 2
    assert lines[0]["error"]["code"] == -32600
    assert lines[1]["error"]["code"] == -32700
